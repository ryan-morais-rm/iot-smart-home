"""Dispositivos virtuais da borda (POO).

    Dispositivo (ABC) ──┬─ SensorPIR
                        ├─ SensorContato
                        └─ CameraIP
    Atuador (ABC)     ──┬─ Sirene
                        └─ Refletor

Cada dispositivo tem IP (dado pelo Roteador), enlace (wifi/ethernet), fila
local de eventos e um Transporte que decide como falar com o broker.
"""
from __future__ import annotations

import math
import random
import time
from abc import ABC, abstractmethod
from collections import deque

from .bus import Bus
from .config import distancia
from .dominio import (TOPICO_COMANDO, TOPICO_SENSORES, TOPICO_STATUS, Evento,
                      agora_iso)
from .mundo import Ator, Mundo
from .roteador import Roteador
from .transporte import Transporte


def _lim(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return max(a, min(b, x))


# =============================================================== sensores
class Dispositivo(ABC):
    tipo_dispositivo = "generico"

    def __init__(self, cfg: dict, roteador: Roteador, transporte: Transporte, seed) -> None:
        self.id, self.zona, self.pos = cfg["id"], cfg["zona"], tuple(cfg["pos"])
        self.enlace = cfg.get("enlace", "wifi")
        self.roteador, self.transporte = roteador, transporte
        self.rng = random.Random(f"{seed}-{self.id}")        # reprodutivel por dispositivo
        self.ip = roteador.registrar(self.id, cfg.get("segmento", "sensores"))
        self.fila: deque[Evento] = deque(maxlen=cfg.get("fila_max", 500))
        self.descartados_fila = 0
        self._n = 0

    # ----------------------------------------------------------- interface
    @abstractmethod
    def sentir(self, mundo: Mundo, t: float) -> None:
        """Observa o mundo neste passo e, se detectar algo, chama emitir()."""

    # ------------------------------------------------------------ eventos
    @property
    def topico(self) -> str:
        return TOPICO_SENSORES.format(zona=self.zona, dispositivo=self.id)

    def emitir(self, tipo: str, intensidade: float, confianca: float, ator: Ator | None, t: float) -> None:
        self._n += 1
        ev = Evento(
            id=f"{self.id}-{self._n:05d}", dispositivo=self.id,
            tipo_dispositivo=self.tipo_dispositivo, tipo=tipo, zona=self.zona,
            intensidade=_lim(intensidade), confianca=_lim(confianca), sim_t=t,
            timestamp=agora_iso(), emitido_em=time.time(),
            gt_classe=ator.classe if ator else "nenhum", gt_id=ator.id if ator else "",
        )
        if len(self.fila) == self.fila.maxlen:
            self.descartados_fila += 1                        # fila cheia: perde o mais antigo
        self.fila.append(ev)
        self.tick(t)

    def tick(self, t: float) -> None:
        """Tenta esvaziar a fila local, preservando a ordem."""
        while self.fila:
            ok, lat = self.roteador.transmitir(self)
            if not ok:
                return                                         # rede fora: tenta no proximo passo
            ev = self.fila.popleft()
            ev.enviado_em, ev.enviado_sim_t, ev.lat_link_ms = time.time(), t, lat
            self.transporte.enviar(self.topico, ev.to_dict())

    def status(self) -> dict:
        return {"id": self.id, "tipo": self.tipo_dispositivo, "zona": self.zona, "ip": self.ip,
                "enlace": self.enlace, "transporte": self.transporte.nome}


class SensorPIR(Dispositivo):
    """Sensor de movimento infravermelho (ex.: HC-SR501), alcance circular."""
    tipo_dispositivo = "pir"

    def __init__(self, cfg, roteador, transporte, seed, espurio_hora: float = 0.0) -> None:
        super().__init__(cfg, roteador, transporte, seed)
        self.alcance = cfg["alcance"]
        self.limiar = cfg.get("limiar", 0.15)                  # limiar de sensibilidade
        self.cooldown = cfg.get("cooldown_s", 3.0)
        self.prob = cfg.get("prob_deteccao", 0.85)
        self.espurio = espurio_hora / 3600.0
        self._livre_em = 0.0

    def sentir(self, mundo: Mundo, t: float) -> None:
        if t < self._livre_em:
            return
        melhor: tuple[float, Ator] | None = None
        for a in mundo.atores:
            d = distancia(self.pos, a.pos)
            if d > self.alcance:
                continue
            inten = _lim(a.intensidade(self.rng) * (1 - 0.15 * d / self.alcance))
            if inten >= self.limiar and self.rng.random() < self.prob:
                if melhor is None or inten > melhor[0]:
                    melhor = (inten, a)
        if melhor:
            self.emitir("movimento", melhor[0], melhor[0], melhor[1], t)
            self._livre_em = t + self.cooldown
        elif self.rng.random() < self.espurio * mundo.dt:      # disparo falso eletronico
            inten = self.rng.uniform(0.1, 0.3)
            self.emitir("movimento", inten, inten, None, t)
            self._livre_em = t + self.cooldown


class SensorContato(Dispositivo):
    """Contato magnetico (reed switch) de porta/janela: so intruso abre."""
    tipo_dispositivo = "contato"

    def __init__(self, cfg, roteador, transporte, seed) -> None:
        super().__init__(cfg, roteador, transporte, seed)
        self.raio = cfg.get("raio", 1.0)
        self.rearme_s = cfg.get("rearme_s", 60.0)
        self._livre_em = 0.0

    def sentir(self, mundo: Mundo, t: float) -> None:
        if t < self._livre_em:
            return
        for a in mundo.atores:
            if a.classe == "intruso" and distancia(self.pos, a.pos) <= self.raio and self.rng.random() < 0.9:
                self.emitir("contato_aberto", 1.0, 1.0, a, t)
                self._livre_em = t + self.rearme_s
                return


class CameraIP(Dispositivo):
    """Camera IP com campo de visao e deteccao de pessoa (ex.: Tapo C210).

    Modelo do classificador (simplificado, documentado):
      * a classificacao e decidida UMA vez por ator (a mesma pessoa/gato nao
        "troca de classe" a cada quadro);
      * intruso -> "pessoa" (erra para "animal" em 8% dos casos);
      * gato    -> "animal" (erra para "pessoa" em 3% dos casos, com confianca baixa);
      * folha/galho/fruto -> so "movimento";
      * "pessoa" abaixo de `limiar_pessoa` de confianca vira "movimento".
    Grava um clipe de `clip_s` segundos a cada deteccao (para estimar MB/dia).
    """
    tipo_dispositivo = "camera"
    ERRO_INTRUSO_COMO_ANIMAL = 0.08
    ERRO_GATO_COMO_PESSOA = 0.03
    PROB_DETECCAO = {"intruso": 0.9, "gato": 0.7}              # demais: 0.1
    PRIORIDADE = {"intruso": 0, "gato": 1}

    def __init__(self, cfg, roteador, transporte, seed) -> None:
        super().__init__(cfg, roteador, transporte, seed)
        self.alcance, self.fov = cfg["alcance"], cfg["fov_graus"]
        n = math.hypot(*cfg["direcao"])
        self.dir = (cfg["direcao"][0] / n, cfg["direcao"][1] / n)
        self.limiar_pessoa = cfg.get("limiar_pessoa", 0.6)
        self.cooldown = cfg.get("cooldown_s", 2.0)
        self.video = cfg["video"]
        self._visto: dict[str, str] = {}                       # ator.id -> classe aparente
        self._livre_em = 0.0
        self._grav_ate = 0.0
        self.segundos_gravados = 0.0

    def _no_campo(self, p) -> bool:
        dx, dy = p[0] - self.pos[0], p[1] - self.pos[1]
        d = math.hypot(dx, dy)
        if d > self.alcance:
            return False
        if d < 1e-6:
            return True
        return (dx * self.dir[0] + dy * self.dir[1]) / d >= math.cos(math.radians(self.fov / 2))

    def _classe_aparente(self, a: Ator) -> str:
        if a.id not in self._visto:
            if a.classe == "intruso":
                self._visto[a.id] = "animal" if self.rng.random() < self.ERRO_INTRUSO_COMO_ANIMAL else "pessoa"
            elif a.classe == "gato":
                self._visto[a.id] = "pessoa" if self.rng.random() < self.ERRO_GATO_COMO_PESSOA else "animal"
            else:
                self._visto[a.id] = "movimento"
        return self._visto[a.id]

    def _gravar(self, t: float) -> None:
        clip = self.video["clip_s"]
        if t >= self._grav_ate:
            self.segundos_gravados += clip
        else:
            self.segundos_gravados += (t + clip) - self._grav_ate
        self._grav_ate = t + clip

    def megabytes(self) -> float:
        return self.segundos_gravados * self.video["bitrate_kbps"] / 8000.0

    def sentir(self, mundo: Mundo, t: float) -> None:
        if t < self._livre_em:
            return
        vistos = [a for a in mundo.atores if self._no_campo(a.pos)
                  and self.rng.random() < self.PROB_DETECCAO.get(a.classe, 0.1)]
        if not vistos:
            return
        a = min(vistos, key=lambda x: self.PRIORIDADE.get(x.classe, 2))
        tipo = self._classe_aparente(a)
        if tipo == "pessoa":
            conf = _lim(self.rng.gauss(0.88, 0.06)) if a.classe == "intruso" else _lim(self.rng.gauss(0.60, 0.08))
        elif tipo == "animal":
            conf = _lim(self.rng.gauss(0.85, 0.07))
        else:
            conf = _lim(self.rng.gauss(0.30, 0.10))
        if tipo == "pessoa" and conf < self.limiar_pessoa:
            tipo, conf = "movimento", conf
        self._gravar(t)
        self.emitir(tipo, a.intensidade(self.rng), conf, a, t)
        self._livre_em = t + self.cooldown

    def status(self) -> dict:
        return {**super().status(), "video": f"{self.video['resolucao']}@{self.video['fps']}fps {self.video['bitrate_kbps']}kbps"}


# =============================================================== atuadores
class Atuador(ABC):
    """Saida acionada por modulo rele 5V. Escuta comandos MQTT e reporta estado."""
    sufixo = "atuador"

    def __init__(self, cfg: dict, bus: Bus) -> None:
        self.id, self.zona, self.bus = cfg["id"], cfg["zona"], bus
        self.ligado = False
        self._desliga_em = 0.0
        self._t = 0.0
        bus.subscribe(self.filtro_comando(), self.ao_comando)
        self._publicar_estado()

    def filtro_comando(self) -> str:
        return TOPICO_COMANDO.format(zona="+", atuador=self.sufixo)

    def ao_comando(self, topico: str, dados: dict) -> None:
        if dados.get("acao") == "ligar":
            self.ligado = True
            self._desliga_em = self._t + float(dados.get("duracao_s", 60))
        else:
            self.ligado = False
        self._publicar_estado(dados.get("motivo", ""))

    def tick(self, t: float) -> None:
        self._t = t
        if self.ligado and t >= self._desliga_em:
            self.ligado = False
            self._publicar_estado("fim da duracao")

    def _publicar_estado(self, motivo: str = "") -> None:
        self.bus.publish(TOPICO_STATUS.format(dispositivo=self.id),
                         {"id": self.id, "tipo": self.sufixo, "zona": self.zona,
                          "estado": "ligado" if self.ligado else "desligado",
                          "sim_t": self._t, "motivo": motivo}, retain=True)


class Sirene(Atuador):
    sufixo = "sirene"                                          # escuta qualquer zona


class Refletor(Atuador):
    sufixo = "refletor"

    def filtro_comando(self) -> str:                           # so a propria zona
        return TOPICO_COMANDO.format(zona=self.zona, atuador=self.sufixo)
