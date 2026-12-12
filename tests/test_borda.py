"""Testes da logica (sem Docker, sem broker). Rodar:  python -m unittest -v"""
import contextlib
import io
import random
import tempfile
import unittest

from borda.bus import MemoryBus, topico_casa
from borda.config import carregar
from borda.decisao import MotorDecisao
from borda.dispositivos import SensorPIR
from borda.dominio import TOPICO_OCORRENCIA, TOPICO_SENSORES, Evento
from borda.roteador import Roteador
from borda.transporte import LocalSnTransporte


def evento(dispositivo, tipo_disp, tipo, zona, t, inten=0.8, conf=0.9, gt="intruso"):
    return Evento(id=f"{dispositivo}-{t}", dispositivo=dispositivo, tipo_dispositivo=tipo_disp, tipo=tipo,
                  zona=zona, intensidade=inten, confianca=conf, sim_t=t, timestamp="x",
                  enviado_sim_t=t, gt_classe=gt, gt_id="i1").to_dict()


class TestTopicos(unittest.TestCase):
    def test_curingas(self):
        self.assertTrue(topico_casa("residencia/sensores/#", "residencia/sensores/fundos/pir_fundos"))
        self.assertTrue(topico_casa("residencia/comandos/+/sirene", "residencia/comandos/casa/sirene"))
        self.assertFalse(topico_casa("residencia/comandos/+/sirene", "residencia/comandos/casa/refletor"))
        self.assertFalse(topico_casa("a/b", "a/b/c"))


class TestDecisao(unittest.TestCase):
    def setUp(self):
        self.cfg = carregar()
        self.bus = MemoryBus()
        self.alertas = []
        self.bus.subscribe(TOPICO_OCORRENCIA, lambda t, d: self.alertas.append(d))
        self.motor = MotorDecisao(self.bus, self.cfg)
        self.motor.iniciar()

    def pub(self, ev):
        self.bus.publish(TOPICO_SENSORES.format(zona=ev["zona"], dispositivo=ev["dispositivo"]), ev)

    def test_pir_fraco_em_zona_de_exclusao_e_descartado(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.pub(evento("pir_fundos", "pir", "movimento", "fundos", 10, inten=0.3, gt="folha"))
            self.pub(evento("cam_fundos", "camera", "pessoa", "fundos", 11))
        self.assertEqual(self.alertas, [])                     # PIR da folha foi ignorado
        self.assertEqual(self.motor.estat["descartes_zona_exclusao"], 1)

    def test_um_unico_sinal_nao_alerta(self):
        self.pub(evento("pir_fundos", "pir", "movimento", "fundos", 10))
        self.assertEqual(self.alertas, [])

    def test_dois_pir_nao_sao_independentes(self):
        self.pub(evento("pir_lat_esq", "pir", "movimento", "lateral_esq", 10))
        self.pub(evento("pir_fundos", "pir", "movimento", "fundos", 12))
        self.assertEqual(self.alertas, [])

    def test_camera_animal_nao_conta(self):
        self.pub(evento("pir_fundos", "pir", "movimento", "fundos", 10))
        self.pub(evento("cam_fundos", "camera", "animal", "fundos", 11, gt="gato"))
        self.assertEqual(self.alertas, [])

    def test_pir_mais_camera_pessoa_dentro_da_janela_alerta(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.pub(evento("pir_fundos", "pir", "movimento", "fundos", 10))
            self.pub(evento("cam_fundos", "camera", "pessoa", "fundos", 14))
        self.assertEqual(len(self.alertas), 1)
        a = self.alertas[0]
        self.assertEqual((a["camada"], a["severidade"]), ("jardim", "alta"))
        self.assertEqual(len(a["hash_evidencia"]), 64)

    def test_fora_da_janela_nao_alerta(self):
        self.pub(evento("pir_fundos", "pir", "movimento", "fundos", 10))
        self.pub(evento("cam_fundos", "camera", "pessoa", "fundos", 40))
        self.assertEqual(self.alertas, [])

    def test_entrada_e_critica(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.pub(evento("contato_porta", "contato", "contato_aberto", "entrada", 5))
            self.pub(evento("pir_entrada", "pir", "movimento", "entrada", 6))
        self.assertEqual(self.alertas[0]["severidade"], "critica")

    def test_cooldown_evita_alertas_repetidos(self):
        with contextlib.redirect_stdout(io.StringIO()):
            for t in (10, 11, 12, 13):
                self.pub(evento("pir_fundos", "pir", "movimento", "fundos", t))
                self.pub(evento("cam_fundos", "camera", "pessoa", "fundos", t))
        self.assertEqual(len(self.alertas), 1)


class TestFilaOffline(unittest.TestCase):
    def test_evento_fica_na_fila_e_e_enviado_quando_a_rede_volta(self):
        cfg = carregar()
        cfg["rede"]["perda_wifi"] = 0.0
        bus = MemoryBus()
        recebidos = []
        bus.subscribe("residencia/sensores/#", lambda t, d: recebidos.append(d))

        class GatewayFalso:
            def tratar_datagrama(self, bruto):
                from borda.transporte import decodificar_datagrama
                bus.publish(*decodificar_datagrama(bruto))

        roteador = Roteador(cfg, bus, random.Random(1))
        pir_cfg = next(d for d in cfg["dispositivos"] if d["tipo"] == "pir")
        pir = SensorPIR(pir_cfg, roteador, LocalSnTransporte(GatewayFalso()), seed=1)

        roteador.wifi_up = False
        pir.emitir("movimento", 0.9, 0.9, None, t=100.0)
        self.assertEqual((len(pir.fila), len(recebidos)), (1, 0))   # retido

        roteador.wifi_up = True
        pir.tick(130.0)
        self.assertEqual((len(pir.fila), len(recebidos)), (0, 1))   # reenviado
        self.assertEqual(recebidos[0]["sim_t"], 100.0)              # mantem o instante original
        self.assertEqual(recebidos[0]["enviado_sim_t"], 130.0)      # e registra o atraso


class TestServicosSimulados(unittest.TestCase):
    def setUp(self):
        from pathlib import Path
        from borda.servicos_simulados import Historico, ServicosSimulados
        self.tmp = tempfile.TemporaryDirectory()
        self.bus = MemoryBus()
        self.hist = Historico(Path(self.tmp.name) / "h.db")
        self.servicos = ServicosSimulados(self.bus, self.hist, atraso_s=0, prob_atende=1.0)
        self.servicos.iniciar()
        self.notif = []
        self.bus.subscribe("residencia/servicos/notificacao", lambda t, d: self.notif.append(d))

    def tearDown(self):
        self.tmp.cleanup()

    def alerta(self, n=1, t=100.0):
        return {"id": f"ocorr-{n:04d}", "timestamp": "x", "zona": "fundos", "camada": "jardim", "severidade": "alta",
                "confianca": 0.9, "acao_tomada": ["sirene"], "hash_evidencia": "h" * 64,
                "sim_t": t, "sim_t_decisao": t, "emitido_em": 0.0}

    def test_notifica_e_registra_com_internet(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.bus.publish(TOPICO_OCORRENCIA, self.alerta())
        self.assertEqual(self.notif[-1]["estado"], "entregue")
        self.assertEqual(self.hist.linhas()[0][3], "entregue")

    def test_internet_fora_enfileira_e_reenvia_ao_voltar(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.bus.publish("residencia/status/roteador", {"wifi": "up", "internet": "down", "sim_t": 90.0})
            self.bus.publish(TOPICO_OCORRENCIA, self.alerta(t=100.0))
            self.assertEqual(self.notif[-1]["estado"], "enfileirada")
            self.assertEqual(self.hist.linhas()[0][3], "enfileirada")      # registro local nao depende da internet
            self.bus.publish("residencia/status/roteador", {"wifi": "up", "internet": "up", "sim_t": 160.0})
        self.assertEqual(self.notif[-1]["estado"], "entregue")
        self.assertEqual(self.notif[-1]["atraso_s_sim"], 60.0)              # 160 - 100


class TestPlanta(unittest.TestCase):
    def test_svg_valido(self):
        import xml.etree.ElementTree as ET
        from borda.planta import gerar
        raiz = ET.fromstring(gerar(carregar()))
        self.assertTrue(raiz.tag.endswith("svg"))


class TestSimulacaoCompleta(unittest.TestCase):
    def test_fluxo_ponta_a_ponta(self):
        from borda.dryrun import montar
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            sim, logger, motor, _ = montar(seed=42, saida=tmp, verbose=False)
            sim.executar()
        r = logger.ultimo_relatorio
        self.assertIsNotNone(r)
        self.assertEqual(r["deteccao"]["invasoes_simuladas"], 3)
        self.assertGreaterEqual(r["deteccao"]["detectadas"], 2)
        self.assertGreater(r["rede_e_fila"]["eventos_retidos_em_fila"], 0)   # queda de Wi-Fi gerou fila
        self.assertGreater(r["video"]["mb_por_dia_estimado"], 0)
        sv = r["servicos_simulados"]
        self.assertGreater(sv["ocorrencias_recebidas"], 0)
        self.assertGreaterEqual(sv["enfileiradas_por_queda_de_internet"], 1)   # queda de internet programada

    def test_reprodutivel_com_mesma_seed(self):
        from borda.dryrun import montar
        res = []
        for _ in range(2):
            with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
                sim, logger, *_ = montar(seed=5, saida=tmp, verbose=False)
                sim.executar()
            r = logger.ultimo_relatorio
            res.append((r["ruido"]["eventos_brutos_totais"], r["falsos_positivos"]["alertas_totais"]))
        self.assertEqual(res[0], res[1])


if __name__ == "__main__":
    unittest.main()
