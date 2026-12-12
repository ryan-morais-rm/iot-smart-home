"""Barramento de mensagens.

Duas implementacoes da mesma interface:
  * MqttBus   -> MQTT de verdade (paho-mqtt) falando com o Mosquitto.
  * MemoryBus -> em memoria, para testes e para o modo `dry-run` (sem Docker).

Todos os componentes recebem um `Bus` pronto; nenhum deles sabe qual e.
"""
from __future__ import annotations

import json
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Callable

Handler = Callable[[str, Any], None]   # handler(topico, dados_json)


def topico_casa(filtro: str, topico: str) -> bool:
    """Casamento de curingas MQTT: '+' (um nivel) e '#' (resto)."""
    f, t = filtro.split("/"), topico.split("/")
    for i, seg in enumerate(f):
        if seg == "#":
            return True
        if i >= len(t):
            return False
        if seg != "+" and seg != t[i]:
            return False
    return len(f) == len(t)


def _decodificar(bruto: bytes | str) -> Any:
    texto = bruto.decode("utf-8", "replace") if isinstance(bruto, bytes) else bruto
    try:
        return json.loads(texto)
    except ValueError:
        return texto


class Bus(ABC):
    @abstractmethod
    def publish(self, topico: str, dados: Any, retain: bool = False) -> None: ...

    @abstractmethod
    def subscribe(self, filtro: str, handler: Handler) -> None: ...

    def close(self) -> None:
        pass


class MemoryBus(Bus):
    """Broker em memoria. Entrega sincrona (simples e deterministica)."""

    def __init__(self) -> None:
        self._subs: list[tuple[str, Handler]] = []
        self.retidas: dict[str, Any] = {}

    def publish(self, topico: str, dados: Any, retain: bool = False) -> None:
        dados = json.loads(json.dumps(dados))        # mesmo "round trip" do fio
        if retain:
            self.retidas[topico] = dados
        for filtro, handler in list(self._subs):
            if topico_casa(filtro, topico):
                handler(topico, dados)

    def subscribe(self, filtro: str, handler: Handler) -> None:
        self._subs.append((filtro, handler))
        for topico, dados in list(self.retidas.items()):
            if topico_casa(filtro, topico):
                handler(topico, dados)


class MqttBus(Bus):
    """Cliente MQTT real (paho-mqtt 2.x), com reconexao e re-assinatura."""

    def __init__(self, client_id: str, host: str, port: int = 1883) -> None:
        import paho.mqtt.client as mqtt            # import tardio: dry-run nao exige paho

        self._handlers: list[tuple[str, Handler]] = []
        self._c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=client_id)
        self._c.on_connect = self._ao_conectar
        self._c.on_message = self._ao_mensagem
        for tentativa in range(1, 61):             # espera o broker subir
            try:
                self._c.connect(host, port, keepalive=30)
                break
            except OSError:
                print(f"[bus:{client_id}] aguardando broker {host}:{port} ({tentativa}/60)", flush=True)
                time.sleep(1)
        else:
            raise ConnectionError(f"broker {host}:{port} indisponivel")
        self._c.loop_start()

    @classmethod
    def do_ambiente(cls, client_id: str) -> "MqttBus":
        return cls(client_id, os.environ.get("MQTT_HOST", "localhost"),
                   int(os.environ.get("MQTT_PORT", "1883")))

    def _ao_conectar(self, client, userdata, flags, reason_code, properties=None) -> None:
        for filtro, _ in self._handlers:
            client.subscribe(filtro, qos=1)

    def _ao_mensagem(self, client, userdata, msg) -> None:
        dados = _decodificar(msg.payload)
        for filtro, handler in list(self._handlers):
            if topico_casa(filtro, msg.topic):
                try:
                    handler(msg.topic, dados)
                except Exception as exc:           # um handler com bug nao derruba o cliente
                    print(f"[bus] erro em handler de {msg.topic}: {exc!r}", flush=True)

    def publish(self, topico: str, dados: Any, retain: bool = False) -> None:
        corpo = dados if isinstance(dados, str) else json.dumps(dados, ensure_ascii=False)
        self._c.publish(topico, corpo, qos=1, retain=retain)

    def subscribe(self, filtro: str, handler: Handler) -> None:
        self._handlers.append((filtro, handler))
        if self._c.is_connected():
            self._c.subscribe(filtro, qos=1)

    def close(self) -> None:
        self._c.loop_stop()
        self._c.disconnect()


def dormir_para_sempre() -> None:
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
