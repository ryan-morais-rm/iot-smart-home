"""Entidade Roteador: enderecamento, firewall entre segmentos e enlaces.

E um objeto de simulacao (nao roteia pacotes de verdade). Ele decide, a cada
transmissao de um dispositivo, se o pacote passa, e com que latencia:
  * Wi-Fi: pode cair (falhas programadas) ou perder pacotes;
  * Internet (link da operadora): pode cair; a LAN continua funcionando;
  * Ethernet: estavel e rapido.
Quando a transmissao falha, o dispositivo guarda o evento na fila local e
reenvia depois (requisito: funcionar durante queda de rede).
"""
from __future__ import annotations

import ipaddress
import random

from .bus import Bus
from .dominio import TOPICO_STATUS


class Roteador:
    def __init__(self, cfg: dict, bus: Bus, rng: random.Random) -> None:
        r = cfg["rede"]
        self.bus, self.rng = bus, rng
        self.segmentos = {n: ipaddress.ip_network(c) for n, c in r["segmentos"].items()}
        self.firewall = r.get("firewall", [])
        self.perda_wifi = r.get("perda_wifi", 0.0)
        self.falhas = r.get("falhas", [])
        self.ips: dict[str, str] = {}
        self._proximo = {n: 100 for n in self.segmentos}      # DHCP simulado a partir do .100
        self.wifi_up = True
        self.internet_up = True
        self.estat = {"enviados": 0, "perdidos": 0, "bloqueados_queda": 0}

    # --------------------------------------------------------- enderecamento
    def registrar(self, dispositivo_id: str, segmento: str) -> str:
        rede = self.segmentos[segmento]
        ip = str(rede.network_address + self._proximo[segmento])
        self._proximo[segmento] += 1
        self.ips[dispositivo_id] = ip
        return ip

    # -------------------------------------------------------------- firewall
    def permitido(self, de: str, para: str, porta: str) -> bool:
        for regra in self.firewall:
            if regra["de"] == de and regra["para"] == para and regra["porta"] in (porta, "*"):
                return regra["acao"] == "permitir"
        return False                                           # default: negar

    def tabela_firewall(self) -> str:
        linhas = ["  origem     -> destino   porta       acao"]
        for r in self.firewall:
            linhas.append(f"  {r['de']:<10} -> {r['para']:<10} {r['porta']:<10} {r['acao']}")
        linhas.append("  (qualquer outro fluxo: NEGAR)")
        return "\n".join(linhas)

    # ----------------------------------------------------------------- enlaces
    def atualizar(self, t: float) -> None:
        """Aplica as falhas programadas (wifi / internet) e publica o status."""
        def fora(tipo: str) -> bool:
            return any(f["tipo"] == tipo and f["t"] <= t < f["t"] + f["duracao_s"] for f in self.falhas)
        wifi, internet = not fora("wifi"), not fora("internet")
        if (wifi, internet) != (self.wifi_up, self.internet_up):
            self.wifi_up, self.internet_up = wifi, internet
            self.bus.publish(TOPICO_STATUS.format(dispositivo="roteador"),
                             {"wifi": "up" if wifi else "down", "internet": "up" if internet else "down",
                              "sim_t": t}, retain=True)

    def transmitir(self, dispositivo) -> tuple[bool, float]:
        """Retorna (passou?, latencia_ms)."""
        if dispositivo.enlace == "wifi":
            if not self.wifi_up:
                self.estat["bloqueados_queda"] += 1
                return False, 0.0
            if self.rng.random() < self.perda_wifi:
                self.estat["perdidos"] += 1
                return False, 0.0
            lat = max(2.0, self.rng.gauss(12, 5))
        else:
            lat = max(0.5, self.rng.gauss(1.5, 0.5))
        self.estat["enviados"] += 1
        return True, lat
