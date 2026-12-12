"""Camada de SERVICOS SIMULADA (escopo independente do projeto do Ryan).

O trabalho e feito em dupla com partes independentes: a camada real de
servicos (Asterisk/SIP, URA, TTS, MySQL, VPN) e do Gabriel e NAO e executada
aqui. Para a cadeia  deteccao -> verificacao -> dissuasao -> REGISTRO ->
NOTIFICACAO  poder ser demonstrada e medida de ponta a ponta, este modulo
simula o MINIMO dessa camada, usando apenas o contrato de docs/CONTRATO.md:

  * historico de ocorrencias em SQLite (substituto do MySQL);
  * "ligacao" ao proprietario: so um texto de TTS impresso, sem telefonia;
  * URA: a tecla pressionada e sorteada (seed fixa);
  * tentativas de reenvio quando "ninguem atende";
  * FILA de notificacoes quando a internet cai (reenvia quando volta).

NADA daqui e medicao real de telefonia, VPN ou banco de producao.
Ver docs/DOCUMENTO_FINAL.md (limitacoes).
"""
from __future__ import annotations

import json
import os
import random
import sqlite3
import threading
import time
from pathlib import Path

from .bus import Bus, MqttBus, dormir_para_sempre
from .dominio import (TOPICO_INICIO, TOPICO_NOTIFICACAO, TOPICO_OCORRENCIA,
                      TOPICO_RESPOSTA, TOPICO_STATUS, agora_iso)

TEMPLATE_TTS = ("Alerta de seguranca. Possivel invasao na zona {zona}, severidade {severidade}. "
                "Pressione 1 para confirmar a invasao ou 2 para ignorar.")


class Historico:
    """Historico de ocorrencias em SQLite (no lugar do MySQL do Gabriel)."""

    def __init__(self, caminho: Path) -> None:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(caminho), check_same_thread=False)
        self.limpar()

    def limpar(self) -> None:
        with self._lock:
            self._db.executescript("""
                DROP TABLE IF EXISTS ocorrencias;
                CREATE TABLE ocorrencias (
                    id TEXT PRIMARY KEY, timestamp TEXT, zona TEXT, camada TEXT,
                    severidade TEXT, confianca REAL, acoes TEXT, hash_evidencia TEXT,
                    notificacao TEXT, tentativas INTEGER DEFAULT 0, resposta_ura TEXT);
            """)
            self._db.commit()

    def registrar(self, a: dict) -> None:
        with self._lock:
            self._db.execute(
                "INSERT OR REPLACE INTO ocorrencias (id,timestamp,zona,camada,severidade,confianca,acoes,hash_evidencia,notificacao)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (a["id"], a["timestamp"], a["zona"], a["camada"], a["severidade"], a["confianca"],
                 json.dumps(a["acao_tomada"]), a["hash_evidencia"], "pendente"))
            self._db.commit()

    def atualizar(self, alerta_id: str, **campos) -> None:
        with self._lock:
            sets = ", ".join(f"{k}=?" for k in campos)
            self._db.execute(f"UPDATE ocorrencias SET {sets} WHERE id=?", (*campos.values(), alerta_id))
            self._db.commit()

    def linhas(self) -> list[tuple]:
        with self._lock:
            return self._db.execute("SELECT id,zona,severidade,notificacao,tentativas,resposta_ura "
                                    "FROM ocorrencias ORDER BY id").fetchall()


class ServicosSimulados:
    def __init__(self, bus: Bus, historico: Historico, atraso_s: float = 1.0, seed: int = 7,
                 prob_atende: float = 0.8, max_tentativas: int = 3) -> None:
        self.bus, self.hist, self.atraso_s = bus, historico, atraso_s
        self.rng = random.Random(seed)
        self.prob_atende, self.max_tentativas = prob_atende, max_tentativas
        self.internet_up = True
        self.fila: list[dict] = []                    # notificacoes aguardando a internet

    def iniciar(self) -> None:
        self.bus.subscribe(TOPICO_OCORRENCIA, self.ao_ocorrencia)
        self.bus.subscribe(TOPICO_STATUS.format(dispositivo="roteador"), self.ao_roteador)
        self.bus.subscribe(TOPICO_INICIO, self._resetar)

    def _resetar(self, topico, dados) -> None:
        self.fila.clear()
        self.internet_up = True
        self.hist.limpar()

    # ------------------------------------------------------------------ fluxo
    def ao_ocorrencia(self, topico: str, a: dict) -> None:
        self.hist.registrar(a)                        # REGISTRO: local, nao depende da internet
        if self.internet_up:
            self._notificar(a, atraso_sim=0.0)        # NOTIFICACAO
        else:
            self.fila.append(a)
            self.hist.atualizar(a["id"], notificacao="enfileirada")
            self._publicar_notificacao(a, "enfileirada", 0.0, 0)
            print(f"[SERVICOS-SIM] internet fora: notificacao de {a['id']} ficou na FILA", flush=True)

    def ao_roteador(self, topico: str, r: dict) -> None:
        if "internet" not in r:
            return
        voltou = r["internet"] == "up" and not self.internet_up
        self.internet_up = r["internet"] == "up"
        if voltou and self.fila:
            print(f"[SERVICOS-SIM] internet voltou: reenviando {len(self.fila)} notificacao(oes)", flush=True)
            pendentes, self.fila = self.fila, []
            for a in pendentes:
                self._notificar(a, atraso_sim=r["sim_t"] - a["sim_t_decisao"])

    def _notificar(self, a: dict, atraso_sim: float, tentativa: int = 1) -> None:
        texto = TEMPLATE_TTS.format(**a)
        print(f"[SERVICOS-SIM] (simulado) ligando p/ proprietario, tentativa {tentativa} | {a['id']} | TTS: \"{texto}\"", flush=True)
        if self.rng.random() < self.prob_atende:
            self._publicar_notificacao(a, "entregue", atraso_sim, tentativa)
            self.hist.atualizar(a["id"], notificacao="entregue", tentativas=tentativa)
            self._agendar(self._responder, a)
        elif tentativa < self.max_tentativas:
            self._agendar(self._notificar, a, atraso_sim, tentativa + 1)
        else:
            self._publicar_notificacao(a, "sem_atendimento", atraso_sim, tentativa)
            self.hist.atualizar(a["id"], notificacao="sem_atendimento", tentativas=tentativa)

    def _responder(self, a: dict) -> None:
        tecla = "1" if self.rng.random() < (0.8 if a["severidade"] == "critica" else 0.5) else "2"
        resposta = "confirmar" if tecla == "1" else "ignorar"
        self.hist.atualizar(a["id"], resposta_ura=resposta)
        self.bus.publish(TOPICO_RESPOSTA, {"alerta_id": a["id"], "tecla": tecla, "resposta": resposta,
                                           "timestamp": agora_iso()})

    # --------------------------------------------------------------- utilitarios
    def _agendar(self, fn, *args) -> None:
        if self.atraso_s > 0:
            threading.Timer(self.atraso_s, fn, args=args).start()
        else:
            fn(*args)

    def _publicar_notificacao(self, a: dict, estado: str, atraso_sim: float, tentativas: int) -> None:
        self.bus.publish(TOPICO_NOTIFICACAO, {
            "alerta_id": a["id"], "estado": estado, "tentativas": tentativas,
            "atraso_s_sim": round(atraso_sim, 1),
            "disparo_ms": round((time.time() - a["emitido_em"]) * 1000, 1),
            "origem": "simulado"})


def main() -> None:
    bus = MqttBus.do_ambiente("servicos-simulados")
    hist = Historico(Path(os.environ.get("SAIDA_DIR", "saida")) / "historico.db")
    ServicosSimulados(bus, hist).iniciar()
    print("[SERVICOS-SIM] camada de servicos SIMULADA ativa (historico SQLite, TTS em texto, URA sorteada)", flush=True)
    dormir_para_sempre()


if __name__ == "__main__":
    main()
