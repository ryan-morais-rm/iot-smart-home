"""Simulador da borda: monta o terreno virtual e roda o cenario.

Instancia as entidades (Roteador, SensorPIR, SensorContato, CameraIP, Sirene,
Refletor), o Mundo (gatos, folhas, frutos, intrusos) e avanca o relogio de
simulacao. Tudo que sai dos dispositivos passa pelo Roteador e vai por MQTT /
MQTT-SN para o broker de verdade.
"""
from __future__ import annotations

import os
import random
import time

from .bus import Bus, MqttBus
from .config import Terreno, carregar
from .dispositivos import (CameraIP, Dispositivo, Refletor, Sirene,
                           SensorContato, SensorPIR, Atuador)
from .dominio import TOPICO_FIM, TOPICO_INICIO, TOPICO_STATUS
from .mundo import Mundo
from .roteador import Roteador
from .transporte import MqttTransporte, Transporte, UdpSnTransporte


def planta_ascii(terreno: Terreno, dispositivos: list[Dispositivo]) -> str:
    """Desenha a planta (1 m = 1 linha). Util para a apresentacao."""
    W, H = int(terreno.largura), int(terreno.comprimento)
    g = [["· "] * W for _ in range(H)]
    c = terreno.casa
    for y in range(H):
        for x in range(W):
            cx, cy = x + 0.5, y + 0.5
            if c["x_min"] <= cx <= c["x_max"] and c["y_min"] <= cy <= c["y_max"]:
                g[y][x] = "██"
            for a in terreno.arvores:
                if (cx - a["pos"][0]) ** 2 + (cy - a["pos"][1]) ** 2 <= a["raio"] ** 2:
                    g[y][x] = "ff" if a["frutifera"] else "tt"
    marca = {"pir": "P ", "contato": "D ", "camera": "C "}
    for d in dispositivos:
        x, y = min(int(d.pos[0]), W - 1), min(int(d.pos[1]), H - 1)
        g[y][x] = marca.get(d.tipo_dispositivo, "? ")
    linhas = ["   RUA (frente, y=0)  portao em x=6", "   +" + "-" * (2 * W) + "+"]
    linhas += [f"{y:>2} |" + "".join(r) + "|" for y, r in enumerate(g)]
    linhas += ["   +" + "-" * (2 * W) + "+", "   FUNDOS (y=30)",
               "   P=PIR  C=camera  D=contato  ██=casa  tt=arvore  ff=arvore frutifera"]
    return "\n".join(linhas)


class Simulador:
    def __init__(self, cfg: dict, bus: Bus, transporte_sn: Transporte,
                 seed: int | None = None, velocidade: float | None = None,
                 duracao_s: float | None = None, espera_inicial_s: float = 0.0,
                 verbose: bool = True) -> None:
        sim = cfg["simulacao"]
        self.cfg, self.bus = cfg, bus
        self.seed = sim["seed"] if seed is None else seed
        self.duracao = duracao_s or sim["duracao_s"]
        self.dt = sim["passo_s"]
        self.velocidade = velocidade                 # None = o mais rapido possivel
        self.espera_inicial_s = espera_inicial_s
        self.verbose = verbose

        rng = random.Random(self.seed)
        self.terreno = Terreno(cfg)
        self.roteador = Roteador(cfg, bus, random.Random(rng.random()))
        self.mundo = Mundo(cfg, self.terreno, random.Random(rng.random()))

        transporte_mqtt = MqttTransporte(bus)
        self.dispositivos: list[Dispositivo] = []
        for d in cfg["dispositivos"]:
            if d["tipo"] == "pir":
                self.dispositivos.append(SensorPIR(d, self.roteador, transporte_sn, self.seed,
                                                   cfg.get("ruido_espurio_pir_hora", 0)))
            elif d["tipo"] == "contato":
                self.dispositivos.append(SensorContato(d, self.roteador, transporte_sn, self.seed))
            elif d["tipo"] == "camera":
                self.dispositivos.append(CameraIP(d, self.roteador, transporte_mqtt, self.seed))
            else:
                raise ValueError(f"tipo de dispositivo desconhecido: {d['tipo']}")

        self.atuadores: list[Atuador] = []
        for a in cfg["atuadores"]:
            cls = Sirene if a["tipo"] == "sirene" else Refletor
            self.atuadores.append(cls(a, bus))

    # ------------------------------------------------------------ relatorio
    def descrever(self) -> str:
        linhas = ["", planta_ascii(self.terreno, self.dispositivos), "",
                  "Dispositivos e enderecamento (Roteador):"]
        for d in self.dispositivos:
            s = d.status()
            linhas.append(f"  {s['id']:<22} {s['tipo']:<8} zona={s['zona']:<12} ip={s['ip']:<15} "
                          f"{s['enlace']:<8} via {s['transporte']}")
        linhas += ["", "Firewall do Roteador:", self.roteador.tabela_firewall(), ""]
        return "\n".join(linhas)

    # --------------------------------------------------------------- execucao
    def executar(self) -> None:
        if self.verbose:
            print(self.descrever(), flush=True)
        if self.espera_inicial_s:
            print(f"[SIM] aguardando {self.espera_inicial_s:.0f}s para os servicos assinarem os topicos...", flush=True)
            time.sleep(self.espera_inicial_s)

        for d in self.dispositivos:
            self.bus.publish(TOPICO_STATUS.format(dispositivo=d.id), {**d.status(), "estado": "online"}, retain=True)

        self.bus.publish(TOPICO_INICIO, {
            "duracao_s": self.duracao, "seed": self.seed, "velocidade": self.velocidade,
            "intrusos": [{"id": i["id"], "t_inicio": i["t_inicio"], "descricao": i.get("descricao", "")}
                         for i in self.mundo.intrusos_cfg],
            "dispositivos": [d.status() for d in self.dispositivos],
        })
        print(f"[SIM] iniciando: {self.duracao:.0f}s simulados, seed={self.seed}, "
              f"velocidade={self.velocidade or 'maxima'}x", flush=True)

        passos = int(self.duracao / self.dt)
        for i in range(passos):
            t = i * self.dt
            self.roteador.atualizar(t)
            self.mundo.passo(t)
            for d in self.dispositivos:
                d.tick(t)                       # esvazia fila (rede pode ter voltado)
                d.sentir(self.mundo, t)
            for a in self.atuadores:
                a.tick(t)
            if self.velocidade:
                time.sleep(self.dt / self.velocidade)
            if self.verbose and i and i % 600 == 0:
                print(f"[SIM] t={t:.0f}s ({100 * i // passos}%)", flush=True)

        time.sleep(1.0 if self.velocidade else 0)          # deixa as ultimas mensagens chegarem
        self.bus.publish(TOPICO_FIM, {
            "duracao_s": self.duracao,
            "video": {d.id: {"segundos_gravados": d.segundos_gravados, "mb": round(d.megabytes(), 2),
                             **d.video} for d in self.dispositivos if isinstance(d, CameraIP)},
            "rede": dict(self.roteador.estat),
            "fila": {d.id: {"pendentes": len(d.fila), "descartados": d.descartados_fila} for d in self.dispositivos},
            "criados": self.mundo.contagem_criados,
        })
        print("[SIM] simulacao concluida.", flush=True)


def main() -> None:
    cfg = carregar()
    sim = cfg["simulacao"]
    bus = MqttBus.do_ambiente("edge-sim")
    transporte_sn = UdpSnTransporte(os.environ.get("GATEWAY_HOST", "gateway"),
                                    int(os.environ.get("GATEWAY_PORT", "1884")))
    Simulador(cfg, bus, transporte_sn,
              seed=int(os.environ.get("SEED", sim["seed"])),
              velocidade=float(os.environ.get("VELOCIDADE", sim["velocidade"])),
              duracao_s=float(os.environ.get("DURACAO_S", sim["duracao_s"])),
              espera_inicial_s=float(os.environ.get("ESPERA_INICIAL_S", 5))).executar()
    time.sleep(2)
    bus.close()


if __name__ == "__main__":
    main()
