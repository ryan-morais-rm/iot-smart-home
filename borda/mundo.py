"""O "mundo" do terreno: atores que se movem e geram movimento.

Cada ator tem classe (gato, folha, galho, fruto, intruso) e id. Esses sao os
rotulos de verdade (ground truth) usados so para MEDIR o sistema.
"""
from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod

from .config import Terreno, distancia


class Ator(ABC):
    classe = "ator"

    def __init__(self, id: str, pos, t_fim: float) -> None:
        self.id, self.pos, self.t_fim = id, tuple(pos), t_fim
        self.ativo = True

    @abstractmethod
    def mover(self, t: float, dt: float, rng: random.Random, terreno: Terreno) -> None: ...

    @abstractmethod
    def intensidade(self, rng: random.Random) -> float:
        """Intensidade "bruta" do movimento (0..1), vista por um PIR."""


class Gato(Ator):
    classe = "gato"

    def __init__(self, id, pos, t_fim, velocidade, faixa, rng) -> None:
        super().__init__(id, pos, t_fim)
        self.v, self.faixa = velocidade, faixa
        self.rumo = rng.uniform(0, 2 * math.pi)

    def mover(self, t, dt, rng, terreno) -> None:
        if rng.random() < 0.1:
            self.rumo += rng.uniform(-1.2, 1.2)
        x = self.pos[0] + math.cos(self.rumo) * self.v * dt
        y = self.pos[1] + math.sin(self.rumo) * self.v * dt
        self.pos = terreno.limitar(x, y)
        if t >= self.t_fim:
            self.ativo = False

    def intensidade(self, rng) -> float:
        return rng.uniform(*self.faixa)


class ObjetoQueda(Ator):
    """Folha, galho ou fruto: fica perto da arvore por poucos segundos."""

    def __init__(self, classe, id, pos, t_fim, faixa) -> None:
        super().__init__(id, pos, t_fim)
        self.classe = classe
        self.faixa = faixa

    def mover(self, t, dt, rng, terreno) -> None:
        if t >= self.t_fim:
            self.ativo = False

    def intensidade(self, rng) -> float:
        return rng.uniform(*self.faixa)


class Intruso(Ator):
    classe = "intruso"

    def __init__(self, id, trajeto, velocidade, t_fim_dummy=0.0, permanencia_s=4.0) -> None:
        super().__init__(id, trajeto[0], t_fim_dummy)
        self.trajeto = [tuple(p) for p in trajeto]
        self.v = velocidade
        self.alvo = 1
        self.permanencia = permanencia_s
        self._parado_desde: float | None = None

    def mover(self, t, dt, rng, terreno) -> None:
        if self.alvo >= len(self.trajeto):                    # chegou ao destino e fica um tempo
            if self._parado_desde is None:
                self._parado_desde = t
            if t - self._parado_desde >= self.permanencia:
                self.ativo = False
            return
        passo = self.v * dt
        while passo > 0 and self.alvo < len(self.trajeto):
            alvo = self.trajeto[self.alvo]
            d = distancia(self.pos, alvo)
            if d <= passo:
                self.pos = alvo
                passo -= d
                self.alvo += 1
            else:
                f = passo / d
                self.pos = (self.pos[0] + (alvo[0] - self.pos[0]) * f,
                            self.pos[1] + (alvo[1] - self.pos[1]) * f)
                passo = 0

    def intensidade(self, rng) -> float:
        return rng.uniform(0.70, 1.0)


class Mundo:
    def __init__(self, cfg: dict, terreno: Terreno, rng: random.Random) -> None:
        self.terreno, self.rng = terreno, rng
        self.dt = cfg["simulacao"]["passo_s"]
        self.ruido = cfg["ruido"]
        self.atores: list[Ator] = []
        self._n = 0
        self.intrusos_cfg = sorted(cfg.get("invasoes", []), key=lambda i: i["t_inicio"])
        self._pendentes = list(self.intrusos_cfg)
        self.contagem_criados: dict[str, int] = {}

    def passo(self, t: float) -> None:
        # 1) intrusos roteirizados
        while self._pendentes and self._pendentes[0]["t_inicio"] <= t:
            i = self._pendentes.pop(0)
            self._adicionar(Intruso(i["id"], i["trajeto"], i.get("velocidade", 1.2)))
        # 2) ruido natural (processo de Poisson aproximado por passo)
        for classe, p in self.ruido.items():
            if self.rng.random() < p["taxa_hora"] / 3600.0 * self.dt:
                self._criar_ruido(classe, p, t)
        # 3) mover e limpar
        for a in self.atores:
            a.mover(t, self.dt, self.rng, self.terreno)
        self.atores = [a for a in self.atores if a.ativo]

    # --------------------------------------------------------------- internos
    def _adicionar(self, ator: Ator) -> None:
        self.atores.append(ator)
        self.contagem_criados[ator.classe] = self.contagem_criados.get(ator.classe, 0) + 1

    def _proximo_id(self, classe: str) -> str:
        self._n += 1
        return f"{classe}_{self._n:04d}"

    def _ponto_na_arvore(self, arvore: dict) -> tuple[float, float]:
        ang, r = self.rng.uniform(0, 2 * math.pi), arvore["raio"] * math.sqrt(self.rng.random())
        return (arvore["pos"][0] + r * math.cos(ang), arvore["pos"][1] + r * math.sin(ang))

    def _criar_ruido(self, classe: str, p: dict, t: float) -> None:
        dur = self.rng.uniform(*p["duracao_s"])
        arvores = self.terreno.arvores
        if classe == "gato":
            if self.rng.random() < 0.5:
                pos = self._ponto_na_arvore(self.rng.choice(arvores))
            else:
                pos = (self.rng.uniform(0, self.terreno.largura), self.rng.uniform(0, self.terreno.comprimento))
            self._adicionar(Gato(self._proximo_id("gato"), pos, t + dur, p["velocidade"], p["intensidade"], self.rng))
            return
        if classe == "fruto":
            arvores = [a for a in arvores if a.get("frutifera")]
        pos = self._ponto_na_arvore(self.rng.choice(arvores))
        self._adicionar(ObjetoQueda(classe, self._proximo_id(classe), pos, t + dur, p["intensidade"]))
