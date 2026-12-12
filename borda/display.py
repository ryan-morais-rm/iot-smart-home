"""Display: painel de console da casa (entidade "display" do projeto).

Mostra, em tempo real, alertas, comandos aos atuadores, estado da rede e um
painel-resumo periodico. Util para a apresentacao: `docker compose logs -f display`.
"""
from __future__ import annotations

import os
import threading
import time
from collections import Counter

from .bus import Bus, MqttBus, dormir_para_sempre
from .dominio import TOPICO_FIM, TOPICO_INICIO

COR = {"vermelho": "\033[91m", "amarelo": "\033[93m", "verde": "\033[92m",
       "ciano": "\033[96m", "cinza": "\033[90m", "neg": "\033[1m", "fim": "\033[0m"}


def _c(txt: str, cor: str) -> str:
    return f"{COR[cor]}{txt}{COR['fim']}"


class DisplayConsole:
    def __init__(self, bus: Bus, verbose: bool = False, intervalo_painel_s: float = 0.0) -> None:
        self.bus, self.verbose, self.intervalo = bus, verbose, intervalo_painel_s
        self.por_zona: Counter = Counter()
        self.alertas: list[dict] = []
        self.atuadores: dict[str, str] = {}
        self.wifi = "up"
        self.internet = "up"

    def iniciar(self) -> None:
        self.bus.subscribe("residencia/#", self.ao_msg)
        if self.intervalo:
            threading.Thread(target=self._loop_painel, daemon=True).start()

    def ao_msg(self, topico: str, dados) -> None:
        if not isinstance(dados, dict):
            return
        if topico.startswith("residencia/sensores/"):
            self.por_zona[dados["zona"]] += 1
            if self.verbose:
                print(_c(f"  · {dados['dispositivo']:<22} {dados['tipo']:<14} int={dados['intensidade']:.2f} "
                         f"conf={dados['confianca']:.2f} t={dados['sim_t']:.0f}s", "cinza"), flush=True)
        elif topico == "residencia/ocorrencias/confirmada":
            self.alertas.append(dados)
            cor = {"media": "amarelo", "alta": "vermelho", "critica": "vermelho"}[dados["severidade"]]
            print(_c(f"\n🚨 OCORRENCIA {dados['id']} [{dados['severidade'].upper()}] zona={dados['zona']} "
                     f"camada={dados['camada']} confianca={dados['confianca']:.2f}", cor)
                  + _c(f"\n   acoes: {', '.join(dados['acao_tomada'])} | hash {dados['hash_evidencia'][:12]}…", "cinza"), flush=True)
        elif topico == "residencia/ocorrencias/resposta":
            print(_c(f"📞 URA: proprietario respondeu '{dados['resposta']}' ({dados['alerta_id']})", "ciano"), flush=True)
        elif topico.startswith("residencia/status/"):
            if dados.get("tipo") in ("sirene", "refletor"):
                antes = self.atuadores.get(dados["id"])
                self.atuadores[dados["id"]] = dados["estado"]
                if antes != dados["estado"] and (dados["estado"] == "ligado" or antes == "ligado"):
                    icone = "🔊" if dados["tipo"] == "sirene" else "💡"
                    print(_c(f"{icone} {dados['id']} -> {dados['estado']}", "amarelo" if dados["estado"] == "ligado" else "cinza"), flush=True)
            elif "wifi" in dados:
                for enlace in ("wifi", "internet"):
                    if dados[enlace] != getattr(self, enlace):
                        setattr(self, enlace, dados[enlace])
                        nome = "Wi-Fi" if enlace == "wifi" else "Internet"
                        print(_c(f"📡 ROTEADOR: {nome} {dados[enlace].upper()} (t={dados['sim_t']:.0f}s)",
                                 "verde" if dados[enlace] == "up" else "vermelho"), flush=True)
        elif topico == "residencia/servicos/notificacao":
            cor = "ciano" if dados["estado"] == "entregue" else "amarelo"
            extra = f" (atraso {dados['atraso_s_sim']:.0f}s sim.)" if dados["atraso_s_sim"] else ""
            print(_c(f"📞 {dados['alerta_id']}: notificacao {dados['estado']}{extra}", cor), flush=True)
        elif topico == TOPICO_INICIO:
            self.por_zona.clear(); self.alertas.clear()
            print(_c("\n=== SIMULACAO INICIADA ===", "neg"), flush=True)
        elif topico == TOPICO_FIM:
            time.sleep(0.5)
            self.painel()
            print(_c("=== SIMULACAO ENCERRADA ===", "neg"), flush=True)

    def painel(self) -> None:
        ligados = [k for k, v in self.atuadores.items() if v == "ligado"] or ["nenhum"]
        zonas = ", ".join(f"{z}:{n}" for z, n in sorted(self.por_zona.items())) or "-"
        print(_c("┌─ PAINEL " + "─" * 50, "ciano"))
        print(f"│ Wi-Fi: {self.wifi}  Internet: {self.internet}   alertas: {len(self.alertas)}   atuadores ligados: {', '.join(ligados)}")
        print(f"│ eventos brutos por zona: {zonas}")
        print(_c("└" + "─" * 59, "ciano"), flush=True)

    def _loop_painel(self) -> None:
        while True:
            time.sleep(self.intervalo)
            self.painel()


def main() -> None:
    bus = MqttBus.do_ambiente("display")
    DisplayConsole(bus, verbose=os.environ.get("DISPLAY_VERBOSE", "0") == "1", intervalo_painel_s=15).iniciar()
    print("[DISPLAY] painel ativo", flush=True)
    dormir_para_sempre()


if __name__ == "__main__":
    main()
