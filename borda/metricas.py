"""Logger (subscriber Python) + coletor de metricas.

O Logger grava uma copia bruta dos eventos (JSONL). O MetricasColetor usa o
ground truth (gt_*) para calcular, ao fim da simulacao:
  * taxa de deteccao real (invasoes que geraram alerta) e tempo de deteccao;
  * taxa de falsos positivos (alertas sem nenhum evento de intruso);
  * ruido bruto e quanto foi descartado pela correlacao/zonas de exclusao;
  * latencia da borda ate o broker e ate a decisao;
  * MB/dia de video e comportamento da fila offline.
Gera saida/relatorio.json e saida/relatorio.md.
"""
from __future__ import annotations

import json
import os
import threading
import time
from collections import Counter, defaultdict
from pathlib import Path

from .bus import Bus, MqttBus, dormir_para_sempre
from .dominio import (TOPICO_FIM, TOPICO_INICIO, TOPICO_NOTIFICACAO, TOPICO_OCORRENCIA, Evento)


def _pct(valores: list[float], p: float) -> float:
    if not valores:
        return 0.0
    v = sorted(valores)
    return v[int(round(p * (len(v) - 1)))]


class MetricasColetor:
    def __init__(self, saida: Path) -> None:
        self.saida = saida
        self.resetar()

    def resetar(self) -> None:
        self.inicio: dict = {}
        self.eventos: list[Evento] = []
        self.latencias_ms: list[float] = []
        self.eventos_com_fila = 0
        self.alertas: list[dict] = []
        self.notificacoes: list[dict] = []

    def registrar_evento(self, ev: Evento, recebido_em: float) -> None:
        self.eventos.append(ev)
        if ev.enviado_sim_t - ev.sim_t > 0.5:
            self.eventos_com_fila += 1                          # ficou retido na fila local
        else:
            self.latencias_ms.append((recebido_em - ev.enviado_em) * 1000 + ev.lat_link_ms)

    # ------------------------------------------------------------- calculo
    def calcular(self, fim: dict) -> dict:
        duracao = fim.get("duracao_s") or self.inicio.get("duracao_s") or 1
        horas = duracao / 3600
        ids_em_alerta = {e["id"] for a in self.alertas for e in a["evidencias"]}

        # --- deteccao real
        intrusos = self.inicio.get("intrusos", [])
        deteccoes = []
        for i in intrusos:
            tempos = [a["sim_t_decisao"] for a in self.alertas
                      if any(e["gt_id"] == i["id"] for e in a["evidencias"])]
            sinais = sum(1 for e in self.eventos if e.gt_id == i["id"])
            deteccoes.append({"id": i["id"], "descricao": i.get("descricao", ""),
                              "t_inicio": i["t_inicio"], "sinais_brutos": sinais,
                              "detectado": bool(tempos),
                              "tempo_ate_alerta_s": round(min(tempos) - i["t_inicio"], 1) if tempos else None})
        detectados = sum(1 for d in deteccoes if d["detectado"])

        # --- classificacao dos alertas (usa o ground truth)
        #   verdadeiro  : >= 2 tipos de dispositivo DIFERENTES viram o intruso (correlacao genuina)
        #   coincidencia: so 1 tipo viu o intruso; o outro sinal foi ruido que coincidiu no tempo
        #   falso       : nenhum sinal veio de intruso (ruido puro virou alerta)
        def classe_alerta(a: dict) -> str:
            tipos = {e["tipo_dispositivo"] for e in a["evidencias"] if e["gt_classe"] == "intruso"}
            return "verdadeiro" if len(tipos) >= 2 else ("coincidencia" if tipos else "falso")

        classes = Counter(classe_alerta(a) for a in self.alertas)
        falsos = [a for a in self.alertas if classe_alerta(a) == "falso"]
        coinc = [a for a in self.alertas if classe_alerta(a) == "coincidencia"]
        n_alertas = len(self.alertas)

        # --- ruido bruto x correlacao
        ruido = [e for e in self.eventos if e.gt_classe != "intruso"]
        ruido_escalou = [e for e in ruido if e.id in ids_em_alerta]
        # baseline: sem correlacao, todo evento bruto viraria alerta
        base_falsos = len(ruido)
        base_total = len(self.eventos)

        lat = self.latencias_ms
        lat_dec = [a["latencia_decisao_ms"] for a in self.alertas if a["atraso_fila_s"] <= 0.5]
        mb_total = sum(c["mb"] for c in fim.get("video", {}).values())
        eventos_por_dispositivo = Counter(e.dispositivo for e in self.eventos)
        ruido_por_classe = Counter(e.gt_classe for e in ruido)

        return {
            "duracao_simulada_s": duracao,
            "seed": self.inicio.get("seed"),
            "deteccao": {
                "invasoes_simuladas": len(intrusos), "detectadas": detectados,
                "taxa_deteccao_real": round(detectados / len(intrusos), 3) if intrusos else None,
                "detalhe": deteccoes,
            },
            "falsos_positivos": {
                "alertas_totais": n_alertas,
                "alertas_verdadeiros": classes["verdadeiro"],
                "alertas_por_coincidencia": classes["coincidencia"],
                "alertas_falsos": len(falsos),
                "taxa_falsos_positivos": round(len(falsos) / n_alertas, 3) if n_alertas else 0.0,
                "taxa_alertas_com_ruido": round((len(falsos) + len(coinc)) / n_alertas, 3) if n_alertas else 0.0,
                "alertas_falsos_por_hora": round(len(falsos) / horas, 2),
                "detalhe": [{"id": a["id"], "zona": a["zona"], "classe": classe_alerta(a),
                             "causa": sorted({e["gt_classe"] for e in a["evidencias"]})}
                            for a in falsos + coinc],
            },
            "ruido": {
                "eventos_brutos_totais": base_total,
                "eventos_de_ruido": len(ruido),
                "ruido_que_virou_evidencia_de_alerta": len(ruido_escalou),
                "taxa_descarte_de_ruido": round(1 - len(ruido_escalou) / len(ruido), 3) if ruido else 1.0,
                "por_classe": dict(ruido_por_classe),
                "baseline_sem_correlacao": {
                    "alertas": base_total, "falsos": base_falsos,
                    "taxa_falsos_positivos": round(base_falsos / base_total, 3) if base_total else 0.0,
                },
            },
            "eventos_por_dispositivo": dict(eventos_por_dispositivo),
            "latencia": {
                "borda_ate_broker_ms": {"media": round(sum(lat) / len(lat), 1) if lat else 0,
                                         "p95": round(_pct(lat, 0.95), 1), "max": round(max(lat), 1) if lat else 0,
                                         "amostras": len(lat)},
                "borda_ate_decisao_ms": {"media": round(sum(lat_dec) / len(lat_dec), 1) if lat_dec else 0,
                                         "p95": round(_pct(lat_dec, 0.95), 1), "amostras": len(lat_dec)},
                "observacao": "inclui a latencia simulada do enlace (Roteador); exclui eventos retidos em fila offline",
            },
            "rede_e_fila": {
                "roteador": fim.get("rede", {}), "eventos_retidos_em_fila": self.eventos_com_fila,
                "atraso_max_fila_s": round(max([a["atraso_fila_s"] for a in self.alertas] + [0]), 1),
                "filas": fim.get("fila", {}),
            },
            "servicos_simulados": self._servicos(),
            "video": {
                "por_camera": fim.get("video", {}), "mb_simulados": round(mb_total, 1),
                "mb_por_dia_estimado": round(mb_total * 86400 / duracao, 0),
                "local_armazenamento": "nao gravado de fato (estimativa por bitrate); politica de retencao fora do escopo desta parte",
            },
        }

    def _servicos(self) -> dict:
        """Resumo da camada de servicos SIMULADA (nao e a parte do Gabriel)."""
        final: dict[str, dict] = {}
        enfileiradas = set()
        for n in self.notificacoes:
            if n["estado"] == "enfileirada":
                enfileiradas.add(n["alerta_id"])
            else:
                final[n["alerta_id"]] = n                      # ultimo estado vence
        entregues = [n for n in final.values() if n["estado"] == "entregue"]
        disparo = [n["disparo_ms"] for n in entregues if n["atraso_s_sim"] == 0]
        return {
            "aviso": "SIMULADO: sem telefonia, sem VPN, sem MySQL. Nao substitui as medicoes do Gabriel.",
            "ocorrencias_recebidas": len(self.alertas),
            "notificacoes_entregues": len(entregues),
            "sem_atendimento": sum(1 for n in final.values() if n["estado"] == "sem_atendimento"),
            "enfileiradas_por_queda_de_internet": len(enfileiradas),
            "atraso_max_por_fila_s_sim": max([n["atraso_s_sim"] for n in final.values()] + [0]),
            "disparo_da_chamada_ms_media": round(sum(disparo) / len(disparo), 1) if disparo else 0,
            "tentativas_medias": round(sum(n["tentativas"] for n in entregues) / len(entregues), 2) if entregues else 0,
        }

    # ------------------------------------------------------------ saidas
    def salvar(self, r: dict) -> None:
        self.saida.mkdir(parents=True, exist_ok=True)
        (self.saida / "relatorio.json").write_text(json.dumps(r, indent=2, ensure_ascii=False), encoding="utf-8")
        (self.saida / "relatorio.md").write_text(self.markdown(r), encoding="utf-8")

    @staticmethod
    def markdown(r: dict) -> str:
        d, f, ru, la, v, rd = r["deteccao"], r["falsos_positivos"], r["ruido"], r["latencia"], r["video"], r["rede_e_fila"]
        L = ["# Relatorio de medicoes da borda", "",
             f"Simulacao: {r['duracao_simulada_s']:.0f} s simulados (seed {r['seed']}).", "",
             "## Objetivo do Ryan: detectar invasao e separar ruido do terreno", "",
             "| Metrica | Valor |", "|---|---|",
             f"| Invasoes simuladas / detectadas | {d['invasoes_simuladas']} / {d['detectadas']} |",
             f"| **Taxa de deteccao real** | {d['taxa_deteccao_real']} |",
             f"| Alertas totais | {f['alertas_totais']} |",
             f"| Alertas verdadeiros (>= 2 tipos de sensor viram o invasor) | {f['alertas_verdadeiros']} |",
             f"| Alertas por coincidencia (1 sinal do invasor + 1 de ruido) | {f['alertas_por_coincidencia']} |",
             f"| Alertas falsos (so ruido virou alerta) | {f['alertas_falsos']} |",
             f"| **Taxa de falsos positivos** (alertas falsos / alertas) | {f['taxa_falsos_positivos']} ({f['alertas_falsos_por_hora']}/h) |",
             f"| Taxa de alertas com ruido envolvido (falsos + coincidencia) | {f['taxa_alertas_com_ruido']} |",
             f"| Eventos brutos / de ruido | {ru['eventos_brutos_totais']} / {ru['eventos_de_ruido']} |",
             f"| Ruido descartado pela correlacao e zonas de exclusao | {ru['taxa_descarte_de_ruido'] * 100:.1f}% |",
             f"| Sem correlacao (baseline): falsos positivos | {ru['baseline_sem_correlacao']['taxa_falsos_positivos'] * 100:.1f}% "
             f"({ru['baseline_sem_correlacao']['falsos']} de {ru['baseline_sem_correlacao']['alertas']} alertas) |", "",
             "### Invasoes", "", "| Invasor | Trajeto | Sinais brutos | Detectado | Tempo ate o alerta (s) |", "|---|---|---|---|---|"]
        for x in d["detalhe"]:
            L.append(f"| {x['id']} | {x['descricao']} | {x['sinais_brutos']} | {'sim' if x['detectado'] else 'NAO'} | {x['tempo_ate_alerta_s']} |")
        L += ["", "### Ruido por classe", "", "| Classe | Eventos |", "|---|---|"]
        L += [f"| {k} | {n} |" for k, n in sorted(ru["por_classe"].items())]
        b, dd = la["borda_ate_broker_ms"], la["borda_ate_decisao_ms"]
        L += ["", "## Latencia", "", "| Trecho | Media (ms) | p95 (ms) | Amostras |", "|---|---|---|---|",
              f"| Evento fisico -> publicacao no broker | {b['media']} | {b['p95']} | {b['amostras']} |",
              f"| Evento fisico -> ocorrencia confirmada | {dd['media']} | {dd['p95']} | {dd['amostras']} |",
              "", f"_{la['observacao']}_", "",
              "## Funcionamento offline (fila local)", "",
              f"- Eventos retidos na fila durante queda de Wi-Fi: **{rd['eventos_retidos_em_fila']}**",
              f"- Maior atraso por fila em um alerta: **{rd['atraso_max_fila_s']} s simulados**",
              f"- Roteador (tentativas bloqueadas = Wi-Fi fora): {rd['roteador']}", "",
              "## Camada de servicos (SIMULADA)", "",
              f"> {r['servicos_simulados']['aviso']}", "",
              f"- Ocorrencias recebidas: {r['servicos_simulados']['ocorrencias_recebidas']} · notificacoes entregues: "
              f"{r['servicos_simulados']['notificacoes_entregues']} · sem atendimento: {r['servicos_simulados']['sem_atendimento']}",
              f"- Notificacoes que ficaram na fila por queda de internet: **{r['servicos_simulados']['enfileiradas_por_queda_de_internet']}** "
              f"(maior atraso: {r['servicos_simulados']['atraso_max_por_fila_s_sim']} s simulados)",
              f"- Disparo da chamada simulada (media): {r['servicos_simulados']['disparo_da_chamada_ms_media']} ms · "
              f"tentativas medias: {r['servicos_simulados']['tentativas_medias']}", "",
              "## Video", "", "| Camera | Resolucao | Segundos gravados | MB |", "|---|---|---|---|"]
        for cam, c in v["por_camera"].items():
            L.append(f"| {cam} | {c['resolucao']}@{c['fps']}fps, {c['bitrate_kbps']} kbps | {c['segundos_gravados']:.0f} | {c['mb']} |")
        L += ["", f"**Estimativa: {v['mb_por_dia_estimado']:.0f} MB/dia** ({v['local_armazenamento']}).", "",
              "### Alertas imprecisos (detalhe)", ""]
        L += [f"- {x['id']} ({x['classe']}) zona {x['zona']}: sinais de {x['causa']}" for x in f["detalhe"]] or ["- nenhum"]
        return "\n".join(L) + "\n"


class Logger:
    """Assina tudo, grava a copia bruta e aciona o coletor de metricas."""

    def __init__(self, bus: Bus, saida: Path, atraso_final_s: float = 3.0) -> None:
        self.bus, self.saida, self.atraso_final_s = bus, saida, atraso_final_s
        self.metricas = MetricasColetor(saida)
        self.ultimo_relatorio: dict | None = None
        self._arquivo = None

    def iniciar(self) -> None:
        self.saida.mkdir(parents=True, exist_ok=True)
        self.bus.subscribe("residencia/sensores/#", self.ao_sensor)
        self.bus.subscribe(TOPICO_OCORRENCIA, self.ao_alerta)
        self.bus.subscribe(TOPICO_NOTIFICACAO, lambda t, d: self.metricas.notificacoes.append(d))
        self.bus.subscribe(TOPICO_INICIO, self.ao_inicio)
        self.bus.subscribe(TOPICO_FIM, self.ao_fim)

    def _gravar(self, tipo: str, dados: dict) -> None:
        if self._arquivo:
            self._arquivo.write(json.dumps({"tipo": tipo, **dados}, ensure_ascii=False) + "\n")
            self._arquivo.flush()

    def ao_inicio(self, topico, dados) -> None:
        self.metricas.resetar()
        self.metricas.inicio = dados
        if self._arquivo:
            self._arquivo.close()
        self._arquivo = open(self.saida / "eventos.jsonl", "w", encoding="utf-8")
        print(f"[LOGGER] nova simulacao: {len(dados.get('intrusos', []))} invasoes roteirizadas", flush=True)

    def ao_sensor(self, topico, dados) -> None:
        self._gravar("evento", dados)
        self.metricas.registrar_evento(Evento.from_dict(dados), time.time())

    def ao_alerta(self, topico, dados) -> None:
        self._gravar("alerta", dados)
        self.metricas.alertas.append(dados)

    def ao_fim(self, topico, dados) -> None:
        if self.atraso_final_s > 0:                              # espera mensagens em transito
            threading.Timer(self.atraso_final_s, self.finalizar, args=(dados,)).start()
        else:
            self.finalizar(dados)

    def finalizar(self, fim: dict) -> None:
        r = self.metricas.calcular(fim)
        self.metricas.salvar(r)
        self.ultimo_relatorio = r
        if self._arquivo:
            self._arquivo.close()
            self._arquivo = None
        print("\n" + self.metricas.markdown(r), flush=True)
        print(f"[LOGGER] relatorio salvo em {self.saida}/relatorio.md e relatorio.json", flush=True)


def main() -> None:
    bus = MqttBus.do_ambiente("logger-metricas")
    Logger(bus, Path(os.environ.get("SAIDA_DIR", "saida"))).iniciar()
    print("[LOGGER] gravando eventos e coletando metricas", flush=True)
    dormir_para_sempre()


if __name__ == "__main__":
    main()
