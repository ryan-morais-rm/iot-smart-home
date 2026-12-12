"""Gera a planta grafica do terreno (SVG) a partir de config/terreno.yaml.

    python -m borda.planta            ->  docs/planta.svg

Mostra: lote 12x30 m, casa, arvores, zonas, alcance dos PIR, campo de visao
das cameras, contatos e a rota de cada invasao simulada.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from .config import carregar

ESC = 24          # pixels por metro
MARG = 50

def _xy(x: float, y: float) -> tuple[float, float]:
    return MARG + x * ESC, MARG + y * ESC


def gerar(cfg: dict) -> str:
    t = cfg["terreno"]
    W, H = t["largura"] * ESC + 2 * MARG + 230, t["comprimento"] * ESC + 2 * MARG
    o: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="Arial, sans-serif" font-size="11">',
        f'<rect width="{W}" height="{H}" fill="white"/>',
        f'<text x="{MARG}" y="22" font-size="15" font-weight="bold">Planta do terreno: 12 m x 30 m (360 m²)</text>',
        f'<defs><clipPath id="lote"><rect x="{MARG}" y="{MARG}" width="{t["largura"] * ESC}" height="{t["comprimento"] * ESC}"/></clipPath></defs>',
    ]
    # zonas
    cores = {"entrada": "#ffe0b2", "lateral_esq": "#e1bee7", "lateral_dir": "#e1bee7", "frente": "#dcedc8", "fundos": "#dcedc8"}
    for z in reversed(t["zonas"]):                       # primeira zona da lista fica por cima
        x0, y0 = _xy(z["x"][0], z["y"][0]); x1, y1 = _xy(z["x"][1], z["y"][1])
        o.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="{cores.get(z["id"], "#eee")}" stroke="#bbb" stroke-dasharray="4 3"/>')
        o.append(f'<text x="{(x0 + x1) / 2}" y="{y0 + 14}" text-anchor="middle" fill="#555" font-size="10">{z["id"].replace("lateral_", "lat.")}</text>')
    # lote
    x0, y0 = _xy(0, 0); x1, y1 = _xy(t["largura"], t["comprimento"])
    o.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{y1 - y0}" fill="none" stroke="black" stroke-width="2"/>')
    # casa
    c = t["casa"]; cx0, cy0 = _xy(c["x_min"], c["y_min"]); cx1, cy1 = _xy(c["x_max"], c["y_max"])
    o.append(f'<rect x="{cx0}" y="{cy0}" width="{cx1 - cx0}" height="{cy1 - cy0}" fill="#cfd8dc" stroke="#455a64" stroke-width="2"/>')
    o.append(f'<text x="{(cx0 + cx1) / 2}" y="{(cy0 + cy1) / 2}" text-anchor="middle" fill="#37474f" font-size="14">CASA</text>')
    # arvores + zona de exclusao
    for a in t["arvores"]:
        ax, ay = _xy(*a["pos"])
        o.append(f'<circle cx="{ax}" cy="{ay}" r="{a["raio"] * ESC}" fill="#66bb6a" fill-opacity="0.35" stroke="#2e7d32" stroke-dasharray="5 3"/>')
        o.append(f'<circle cx="{ax}" cy="{ay}" r="5" fill="#2e7d32"/>')
        o.append(f'<text x="{ax}" y="{ay - a["raio"] * ESC - 4}" text-anchor="middle" fill="#2e7d32" font-size="10">{"frutifera" if a["frutifera"] else "arvore"}</text>')
    # rotas dos invasores
    for i, inv in enumerate(cfg.get("invasoes", [])):
        pts = " ".join(f"{_xy(*p)[0]},{_xy(*p)[1]}" for p in inv["trajeto"])
        o.append(f'<polyline points="{pts}" fill="none" stroke="#d32f2f" stroke-width="2" stroke-dasharray="6 3"/>')
        px, py = _xy(*inv["trajeto"][0])
        o.append(f'<text x="{px + 4}" y="{py + 12}" fill="#d32f2f" font-size="10">{inv["id"]}</text>')
    # dispositivos
    for d in cfg["dispositivos"]:
        px, py = _xy(*d["pos"])
        if d["tipo"] == "pir":
            o.append(f'<circle clip-path="url(#lote)" cx="{px}" cy="{py}" r="{d["alcance"] * ESC}" fill="#1e88e5" fill-opacity="0.06" stroke="#1e88e5" stroke-width="0.8"/>')
            o.append(f'<circle cx="{px}" cy="{py}" r="6" fill="#1e88e5"/>')
        elif d["tipo"] == "contato":
            o.append(f'<rect x="{px - 6}" y="{py - 6}" width="12" height="12" fill="#f9a825" stroke="black"/>')
        else:
            ang = math.atan2(d["direcao"][1], d["direcao"][0]); meio = math.radians(d["fov_graus"] / 2); r = d["alcance"] * ESC
            a1, a2 = ang - meio, ang + meio
            o.append(f'<path clip-path="url(#lote)" d="M {px} {py} L {px + r * math.cos(a1)} {py + r * math.sin(a1)} '
                     f'A {r} {r} 0 0 1 {px + r * math.cos(a2)} {py + r * math.sin(a2)} Z" fill="#8e24aa" fill-opacity="0.12" stroke="#8e24aa" stroke-width="0.8"/>')
            o.append(f'<polygon points="{px},{py - 8} {px + 8},{py + 6} {px - 8},{py + 6}" fill="#8e24aa" stroke="black"/>')
        o.append(f'<text x="{px + 9}" y="{py - 7}" font-size="9" fill="#222">{d["id"]}</text>')
    # portao
    gx, gy = _xy(*t["portao"])
    o.append(f'<rect x="{gx - 18}" y="{gy - 3}" width="36" height="6" fill="#6d4c41"/><text x="{gx}" y="{gy - 8}" text-anchor="middle" font-size="10">portao</text>')
    # legenda
    lx = MARG + t["largura"] * ESC + 25
    L = [("circle", "#1e88e5", "Sensor PIR (circulo = alcance)"), ("tri", "#8e24aa", "Camera IP (leque = campo de visao)"),
         ("sq", "#f9a825", "Contato magnetico (porta/janela)"), ("circ_arv", "#2e7d32", "Arvore (zona de exclusao)"),
         ("linha", "#d32f2f", "Rota de invasao simulada")]
    o.append(f'<text x="{lx}" y="{MARG + 4}" font-weight="bold">Legenda</text>')
    for k, (forma, cor, txt) in enumerate(L):
        y = MARG + 26 + k * 24
        if forma == "circle": o.append(f'<circle cx="{lx + 8}" cy="{y - 4}" r="6" fill="{cor}"/>')
        elif forma == "tri": o.append(f'<polygon points="{lx + 8},{y - 12} {lx + 16},{y + 2} {lx},{y + 2}" fill="{cor}"/>')
        elif forma == "sq": o.append(f'<rect x="{lx + 2}" y="{y - 10}" width="12" height="12" fill="{cor}" stroke="black"/>')
        elif forma == "circ_arv": o.append(f'<circle cx="{lx + 8}" cy="{y - 4}" r="7" fill="#66bb6a" fill-opacity="0.4" stroke="{cor}" stroke-dasharray="3 2"/>')
        else: o.append(f'<line x1="{lx}" y1="{y - 4}" x2="{lx + 18}" y2="{y - 4}" stroke="{cor}" stroke-width="2" stroke-dasharray="5 3"/>')
        o.append(f'<text x="{lx + 26}" y="{y}">{txt}</text>')
    o.append(f'<text x="{lx}" y="{MARG + 26 + len(L) * 24 + 10}" font-weight="bold">Zonas (camadas)</text>')
    for k, (camada, zs) in enumerate(cfg["decisao"]["camadas"].items()):
        o.append(f'<text x="{lx}" y="{MARG + 26 + len(L) * 24 + 30 + k * 18}">{camada}: {", ".join(zs)} → {cfg["decisao"]["severidade"][camada]}</text>')
    o.append(f'<text x="{MARG}" y="{H - 14}" fill="#555">Frente (rua) no topo · fundos embaixo · 1 m = {ESC} px</text>')
    o.append("</svg>")
    return "\n".join(o)


def main() -> None:
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/planta.svg")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(gerar(carregar()), encoding="utf-8")
    print(f"planta gerada em {destino}")


if __name__ == "__main__":
    main()
