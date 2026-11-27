"""STUB da camada do Gabriel (Asterisk + URA + TTS).

Serve so para fechar o fluxo ponta a ponta na demonstracao. O Gabriel
substitui este container pelo servico real, mantendo o MESMO contrato:
  consome  residencia/ocorrencias/confirmada
  publica  residencia/ocorrencias/resposta   (tecla da URA)
"""
from __future__ import annotations

import random
import threading
import time

from .bus import Bus, MqttBus, dormir_para_sempre
from .dominio import TOPICO_OCORRENCIA, TOPICO_RESPOSTA, agora_iso

TEMPLATE_TTS = ("Alerta de seguranca. Possivel invasao na zona {zona}, severidade {severidade}. "
                "Pressione 1 para confirmar a invasao ou 2 para ignorar.")


class ServicoNotificacaoStub:
    def __init__(self, bus: Bus, atraso_s: float = 1.0, seed: int = 7) -> None:
        self.bus, self.atraso_s = bus, atraso_s
        self.rng = random.Random(seed)
        self.chamadas: list[dict] = []

    def iniciar(self) -> None:
        self.bus.subscribe(TOPICO_OCORRENCIA, self.ao_ocorrencia)

    def ao_ocorrencia(self, topico: str, a: dict) -> None:
        texto = TEMPLATE_TTS.format(**a)
        print(f"[ASTERISK-STUB] ligando para o proprietario (alerta {a['id']}) | TTS: \"{texto}\"", flush=True)
        self.chamadas.append(a)
        if self.atraso_s > 0:
            threading.Timer(self.atraso_s, self._responder, args=(a,)).start()
        else:
            self._responder(a)

    def _responder(self, a: dict) -> None:
        p_confirma = 0.8 if a["severidade"] == "critica" else 0.5
        tecla = "1" if self.rng.random() < p_confirma else "2"
        self.bus.publish(TOPICO_RESPOSTA, {
            "alerta_id": a["id"], "tecla": tecla,
            "resposta": "confirmar" if tecla == "1" else "ignorar", "timestamp": agora_iso()})


def main() -> None:
    bus = MqttBus.do_ambiente("servicos-stub")
    ServicoNotificacaoStub(bus).iniciar()
    print("[ASTERISK-STUB] aguardando ocorrencias (substituir pelo servico do Gabriel)", flush=True)
    dormir_para_sempre()


if __name__ == "__main__":
    main()
