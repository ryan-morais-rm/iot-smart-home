"""Contrato de dados do sistema (ver docs/CONTRATO.md).

Os nomes dos topicos e os campos de Evento/Alerta sao o contrato entre a
camada de borda (Ryan) e a camada de servicos (Gabriel).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from datetime import datetime

# ------------------------------------------------------------- topicos MQTT
RAIZ = "residencia"
TOPICO_SENSORES = RAIZ + "/sensores/{zona}/{dispositivo}"     # borda -> decisao
TOPICO_OCORRENCIA = RAIZ + "/ocorrencias/confirmada"           # decisao -> servicos
TOPICO_RESPOSTA = RAIZ + "/ocorrencias/resposta"               # servicos (URA) -> decisao
TOPICO_COMANDO = RAIZ + "/comandos/{zona}/{atuador}"           # decisao -> atuadores
TOPICO_STATUS = RAIZ + "/status/{dispositivo}"                 # retained (online/estado)
TOPICO_NOTIFICACAO = RAIZ + "/servicos/notificacao"            # camada de servicos -> metricas
TOPICO_INICIO = RAIZ + "/sistema/inicio"                       # simulacao (metricas)
TOPICO_FIM = RAIZ + "/sistema/fim"


def agora_iso() -> str:
    return datetime.now().isoformat(timespec="milliseconds")


@dataclass
class Evento:
    """Evento bruto publicado por um sensor/camera."""
    # --- contrato (Relatorio: timestamp, zona, tipo, intensidade, confianca) ---
    id: str
    dispositivo: str
    tipo_dispositivo: str          # pir | contato | camera
    tipo: str                      # movimento | contato_aberto | pessoa | animal
    zona: str
    intensidade: float             # 0..1
    confianca: float               # 0..1
    sim_t: float                   # segundos de simulacao em que o fato ocorreu
    timestamp: str                 # ISO 8601 (relogio real)
    origem: str = "simulado"
    # --- telemetria de transporte (para medir latencia) ---
    emitido_em: float = 0.0        # epoch real em que o evento foi criado
    enviado_em: float = 0.0        # epoch real em que saiu do no (apos fila)
    enviado_sim_t: float = 0.0     # tempo de simulacao em que saiu do no
    lat_link_ms: float = 0.0       # latencia simulada do enlace (roteador)
    # --- ground truth: SO da simulacao, a decisao NAO le estes campos ---
    gt_classe: str = "nenhum"      # intruso | gato | folha | galho | fruto | nenhum
    gt_id: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        for k in ("intensidade", "confianca", "sim_t", "lat_link_ms"):
            d[k] = round(d[k], 3)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Evento":
        nomes = {f.name for f in fields(cls)}
        return cls(**{k: v for k, v in d.items() if k in nomes})


@dataclass
class Alerta:
    """Ocorrencia confirmada, publicada para a camada de servicos."""
    id: str
    timestamp: str
    zona: str
    camada: str                    # perimetro | jardim | entrada
    severidade: str                # media | alta | critica
    confianca: float
    regra: str
    acao_tomada: list[str]
    evidencias: list[dict]
    hash_evidencia: str            # sha256 das evidencias (integridade)
    tipo: str = "invasao_suspeita"
    origem: str = "simulado"
    sim_t: float = 0.0             # instante do evento que fechou a regra
    sim_t_decisao: float = 0.0     # instante em que o ultimo sinal saiu da borda
    latencia_decisao_ms: float = 0.0
    atraso_fila_s: float = 0.0
    emitido_em: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)
