"""Motor de decisao: o papel do Home Assistant no projeto.

Assina os sensores, filtra, correlaciona e decide. Quando dois sinais
INDEPENDENTES concordam dentro de uma janela de poucos segundos, publica a
"ocorrencia confirmada" (consumida pelo Gabriel) e aciona sirene/refletor.

  * Strategy: RegraCorrelacao (hoje: DoisSinaisIndependentes).
  * ZonaExclusao: ignora PIR fraco onde caem folhas, galhos e frutos.
  * Camadas (perimetro/jardim/entrada) definem a severidade da resposta.
  * Cada alerta leva o hash SHA-256 das evidencias (integridade).

NOTA: a decisao NAO le os campos gt_* (ground truth) dos eventos.
"""
from __future__ import annotations

import hashlib
import json
import time
from abc import ABC, abstractmethod
from collections import Counter, deque

from .bus import Bus, MqttBus, dormir_para_sempre
from .config import carregar
from .dominio import (TOPICO_COMANDO, TOPICO_FIM, TOPICO_INICIO, TOPICO_OCORRENCIA,
                      TOPICO_RESPOSTA, Alerta, Evento, agora_iso)


# ----------------------------------------------------------------- regras
class RegraCorrelacao(ABC):
    nome = "abstrata"

    @abstractmethod
    def avaliar(self, evento: Evento, buffer) -> list[Evento] | None:
        """Retorna as evidencias se a regra fechou com `evento`, senao None."""


class DoisSinaisIndependentes(RegraCorrelacao):
    """Fecha quando ha sinais de pelo menos 2 TIPOS DE DISPOSITIVO diferentes
    (PIR, camera, contato) na mesma zona ou em zonas vizinhas, dentro da janela.
    Dois PIRs nao contam como independentes (mesma tecnologia)."""
    nome = "dois_sinais_independentes"

    def __init__(self, janela_s: float, vizinhas: dict[str, list[str]]) -> None:
        self.janela_s, self.vizinhas = janela_s, vizinhas

    def avaliar(self, evento, buffer):
        zonas = {evento.zona, *self.vizinhas.get(evento.zona, [])}
        candidatos = sorted((e for e in buffer
                             if e.zona in zonas and abs(e.sim_t - evento.sim_t) <= self.janela_s),
                            key=lambda e: e.sim_t)
        por_tipo: dict[str, Evento] = {}
        for e in candidatos:
            por_tipo[e.tipo_dispositivo] = e                   # fica o mais recente de cada tipo
        return list(por_tipo.values()) if len(por_tipo) >= 2 else None


class ZonaExclusao:
    """Em zonas de queda de folhas/frutos, PIR com intensidade baixa e ignorado."""

    def __init__(self, zona: str, min_intensidade_pir: float) -> None:
        self.zona, self.min_intensidade_pir = zona, min_intensidade_pir

    def descarta(self, ev: Evento) -> bool:
        return ev.tipo_dispositivo == "pir" and ev.zona == self.zona and ev.intensidade < self.min_intensidade_pir


def criar_regra(d: dict) -> RegraCorrelacao:
    if d["regra"] == "dois_sinais_independentes":
        return DoisSinaisIndependentes(d["janela_s"], d.get("vizinhas", {}))
    raise ValueError(f"regra desconhecida: {d['regra']}")


# ------------------------------------------------------------------ motor
class MotorDecisao:
    def __init__(self, bus: Bus, cfg: dict) -> None:
        d = cfg["decisao"]
        self.bus = bus
        self.regra = criar_regra(d)
        self.exclusoes = {z["zona"]: ZonaExclusao(z["zona"], z["min_intensidade_pir"])
                          for z in d.get("zonas_exclusao", [])}
        self.cooldown = d["cooldown_alerta_s"]
        self.camada_de = {z: c for c, zs in d["camadas"].items() for z in zs}
        self.severidade = d["severidade"]
        self.dissuasao = d["dissuasao"]
        self.resetar()

    def resetar(self) -> None:
        self.buffer: deque[Evento] = deque(maxlen=400)
        self._ultimo_alerta: dict[str, float] = {}
        self._n_alertas = 0
        self.estat: Counter = Counter()

    def iniciar(self) -> None:
        self.bus.subscribe("residencia/sensores/#", self.ao_evento)
        self.bus.subscribe(TOPICO_RESPOSTA, self.ao_resposta)
        self.bus.subscribe(TOPICO_INICIO, lambda t, d: self.resetar())
        self.bus.subscribe(TOPICO_FIM, lambda t, d: self._resumo())

    # ------------------------------------------------------------ pipeline
    def _sinal_valido(self, ev: Evento) -> bool:
        if ev.tipo_dispositivo == "camera" and ev.tipo != "pessoa":
            self.estat["descartes_camera_nao_pessoa"] += 1     # gato/folha: nao e sinal de invasao
            return False
        if ev.tipo_dispositivo == "contato" and ev.tipo != "contato_aberto":
            return False
        exc = self.exclusoes.get(ev.zona)
        if exc and exc.descarta(ev):
            self.estat["descartes_zona_exclusao"] += 1
            return False
        return True

    def ao_evento(self, topico: str, dados: dict) -> None:
        ev = Evento.from_dict(dados)
        self.estat["eventos_recebidos"] += 1
        if not self._sinal_valido(ev):
            return
        self.estat["sinais_validos"] += 1
        self.buffer.append(ev)
        evidencias = self.regra.avaliar(ev, self.buffer)
        if not evidencias:
            return
        camada = self.camada_de.get(ev.zona, "jardim")
        ultimo = self._ultimo_alerta.get(camada)
        if ultimo is not None and abs(ev.sim_t - ultimo) < self.cooldown:
            self.estat["alertas_suprimidos_cooldown"] += 1
            return
        self._ultimo_alerta[camada] = ev.sim_t
        self._confirmar(ev, evidencias, camada)

    def _confirmar(self, gatilho: Evento, evidencias: list[Evento], camada: str) -> None:
        sev = self.severidade[camada]
        agora = time.time()
        resumo = [{"id": e.id, "dispositivo": e.dispositivo, "tipo_dispositivo": e.tipo_dispositivo,
                   "tipo": e.tipo, "zona": e.zona, "sim_t": round(e.sim_t, 1),
                   "confianca": round(e.confianca, 3), "gt_classe": e.gt_classe, "gt_id": e.gt_id}
                  for e in evidencias]
        hash_ev = hashlib.sha256(json.dumps(resumo, sort_keys=True).encode()).hexdigest()
        nao_confia = 1.0
        for e in evidencias:
            nao_confia *= (1 - e.confianca)
        acoes = [f"refletor:{gatilho.zona}"] + (["sirene"] if sev in ("alta", "critica") else []) + ["notificar_proprietario"]
        self._n_alertas += 1
        alerta = Alerta(
            id=f"ocorr-{self._n_alertas:04d}", timestamp=agora_iso(), zona=gatilho.zona, camada=camada,
            severidade=sev, confianca=round(1 - nao_confia, 3), regra=self.regra.nome,
            acao_tomada=acoes, evidencias=resumo, hash_evidencia=hash_ev,
            sim_t=round(gatilho.sim_t, 1),
            sim_t_decisao=round(max(e.enviado_sim_t for e in evidencias), 1),
            latencia_decisao_ms=round((agora - gatilho.enviado_em) * 1000 + gatilho.lat_link_ms, 1),
            atraso_fila_s=round(max(e.enviado_sim_t - e.sim_t for e in evidencias), 1),
            emitido_em=agora,
        )
        self.estat["alertas"] += 1
        self.bus.publish(TOPICO_OCORRENCIA, alerta.to_dict())
        self._comando(gatilho.zona, "refletor", self.dissuasao["refletor_s"], alerta.id, "ocorrencia confirmada")
        if sev in ("alta", "critica"):
            self._comando("casa", "sirene", self.dissuasao["sirene_s"], alerta.id, "ocorrencia confirmada")
        print(f"[DECISAO] {alerta.id} {sev.upper():<7} zona={gatilho.zona:<12} camada={camada:<9} "
              f"conf={alerta.confianca:.2f} sinais={'+'.join(sorted({e.tipo_dispositivo for e in evidencias}))} "
              f"t_sim={alerta.sim_t_decisao:.0f}s", flush=True)

    def _comando(self, zona: str, atuador: str, duracao_s: float, alerta_id: str, motivo: str) -> None:
        self.bus.publish(TOPICO_COMANDO.format(zona=zona, atuador=atuador),
                         {"acao": "ligar", "duracao_s": duracao_s, "alerta_id": alerta_id, "motivo": motivo})

    def ao_resposta(self, topico: str, dados: dict) -> None:
        """Resposta do proprietario pela URA (camada do Gabriel)."""
        if dados.get("resposta") == "confirmar":
            self.estat["invasoes_confirmadas_ura"] += 1
            self._comando("casa", "sirene", self.dissuasao["sirene_confirmada_s"],
                          dados.get("alerta_id", ""), "confirmado pelo proprietario (URA)")
        else:
            self.estat["falsos_alarmes_ura"] += 1              # alimenta ajuste de sensibilidade

    def _resumo(self) -> None:
        print(f"[DECISAO] resumo: {dict(self.estat)}", flush=True)


def main() -> None:
    bus = MqttBus.do_ambiente("motor-decisao")
    MotorDecisao(bus, carregar()).iniciar()
    print("[DECISAO] motor ativo (regra de correlacao + zonas de exclusao)", flush=True)
    dormir_para_sempre()


if __name__ == "__main__":
    main()
