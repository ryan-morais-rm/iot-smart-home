"""Transportes: como um dispositivo entrega uma mensagem ao broker.

  MqttTransporte     -> publica direto no broker (cameras IP, Ethernet).
  UdpSnTransporte    -> envia datagrama UDP ao gateway (nos ESP32, MQTT-SN).
  LocalSnTransporte  -> igual ao anterior, mas chamando o gateway em memoria
                        (somente dry-run/testes).

SIMPLIFICACAO MQTT-SN: usamos um datagrama simples
    b"PUBLISH\\n<topico>\\n<json>"
em vez do formato binario completo do MQTT-SN. O papel e o mesmo
(UDP leve no no -> gateway traduz para MQTT). Ver README, secao Melhorias.
"""
from __future__ import annotations

import json
import socket
from abc import ABC, abstractmethod

from .bus import Bus


def codificar_datagrama(topico: str, dados: dict) -> bytes:
    return b"PUBLISH\n" + topico.encode() + b"\n" + json.dumps(dados).encode()


def decodificar_datagrama(bruto: bytes) -> tuple[str, dict] | None:
    partes = bruto.split(b"\n", 2)
    if len(partes) != 3 or partes[0] != b"PUBLISH":
        return None
    try:
        return partes[1].decode(), json.loads(partes[2])
    except ValueError:
        return None


class Transporte(ABC):
    nome = "abstrato"

    @abstractmethod
    def enviar(self, topico: str, dados: dict) -> None: ...


class MqttTransporte(Transporte):
    nome = "MQTT"

    def __init__(self, bus: Bus) -> None:
        self.bus = bus

    def enviar(self, topico: str, dados: dict) -> None:
        self.bus.publish(topico, dados)


class UdpSnTransporte(Transporte):
    nome = "MQTT-SN/UDP"

    def __init__(self, host: str, porta: int) -> None:
        self.destino = (host, porta)
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def enviar(self, topico: str, dados: dict) -> None:
        self._sock.sendto(codificar_datagrama(topico, dados), self.destino)


class LocalSnTransporte(Transporte):
    nome = "MQTT-SN/local"

    def __init__(self, gateway) -> None:
        self.gateway = gateway

    def enviar(self, topico: str, dados: dict) -> None:
        self.gateway.tratar_datagrama(codificar_datagrama(topico, dados))
