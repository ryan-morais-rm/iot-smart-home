"""Carga da configuracao (YAML) e modelo geometrico do terreno."""
from __future__ import annotations

import math
import os
from pathlib import Path

import yaml


def carregar(caminho: str | None = None) -> dict:
    caminho = caminho or os.environ.get("CONFIG", "config/terreno.yaml")
    if not Path(caminho).exists():                       # permite rodar de qualquer pasta
        alt = Path(__file__).resolve().parent.parent / "config" / "terreno.yaml"
        caminho = str(alt)
    with open(caminho, encoding="utf-8") as f:
        return yaml.safe_load(f)


def distancia(a, b) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


class Terreno:
    """Planta do lote: dimensoes, casa, arvores e zonas."""

    def __init__(self, cfg: dict) -> None:
        t = cfg["terreno"]
        self.largura = t["largura"]
        self.comprimento = t["comprimento"]
        self.casa = t["casa"]
        self.portao = tuple(t["portao"])
        self.arvores = t["arvores"]
        self.zonas = t["zonas"]

    def zona_de(self, x: float, y: float) -> str:
        for z in self.zonas:
            if z["x"][0] <= x <= z["x"][1] and z["y"][0] <= y <= z["y"][1]:
                return z["id"]
        return "fora"

    def limitar(self, x: float, y: float) -> tuple[float, float]:
        return (min(max(x, 0.0), self.largura), min(max(y, 0.0), self.comprimento))
