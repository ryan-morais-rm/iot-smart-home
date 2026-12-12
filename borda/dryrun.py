"""Executa TODO o sistema em um unico processo, sem Docker e sem broker.

    python -m borda.dryrun

Usa MemoryBus no lugar do Mosquitto. A logica (dispositivos, roteador,
gateway, decisao, display, metricas) e exatamente a mesma do modo Docker.
Serve para desenvolver, depurar e rodar os testes rapidamente.
"""
from __future__ import annotations

import sys
from pathlib import Path

from .bus import MemoryBus
from .config import carregar
from .decisao import MotorDecisao
from .display import DisplayConsole
from .gateway import GatewayMqttSn
from .metricas import Logger
from .servicos_simulados import Historico, ServicosSimulados
from .simulador import Simulador
from .transporte import LocalSnTransporte


def montar(cfg: dict | None = None, saida: str = "saida", verbose: bool = True, **kw):
    cfg = cfg or carregar()
    bus = MemoryBus()
    gateway = GatewayMqttSn(bus)
    display = DisplayConsole(bus, verbose=False)
    logger = Logger(bus, Path(saida), atraso_final_s=0)
    motor = MotorDecisao(bus, cfg)
    servicos = ServicosSimulados(bus, Historico(Path(saida) / "historico.db"), atraso_s=0)
    if verbose:
        display.iniciar()
    logger.iniciar(); motor.iniciar(); servicos.iniciar()
    sim = Simulador(cfg, bus, LocalSnTransporte(gateway), verbose=verbose, **kw)
    sim.servicos = servicos
    return sim, logger, motor, display


def main() -> None:
    seed = int(sys.argv[1]) if len(sys.argv) > 1 else None
    sim, logger, motor, display = montar(seed=seed)
    sim.executar()


if __name__ == "__main__":
    main()
