"""Gateway MQTT-SN (simplificado): recebe UDP dos nos e publica no Mosquitto."""
from __future__ import annotations

import os
import socket

from .bus import Bus, MqttBus, dormir_para_sempre
from .transporte import decodificar_datagrama


class GatewayMqttSn:
    def __init__(self, bus: Bus) -> None:
        self.bus = bus
        self.encaminhados = 0
        self.invalidos = 0

    def tratar_datagrama(self, bruto: bytes) -> None:
        msg = decodificar_datagrama(bruto)
        if msg is None:
            self.invalidos += 1
            return
        topico, dados = msg
        self.bus.publish(topico, dados)
        self.encaminhados += 1
        if self.encaminhados % 100 == 0:
            print(f"[GATEWAY] {self.encaminhados} mensagens UDP -> MQTT", flush=True)

    def servir_udp(self, host: str, porta: int) -> None:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind((host, porta))
        print(f"[GATEWAY] escutando UDP {host}:{porta} (MQTT-SN simplificado) -> broker MQTT", flush=True)
        while True:
            bruto, _ = sock.recvfrom(65535)
            self.tratar_datagrama(bruto)


def main() -> None:
    bus = MqttBus.do_ambiente("gateway-mqttsn")
    GatewayMqttSn(bus).servir_udp("0.0.0.0", int(os.environ.get("GATEWAY_PORT", "1884")))


if __name__ == "__main__":
    main()
