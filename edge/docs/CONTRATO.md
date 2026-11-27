# Contrato de dados (Ryan ⇄ Gabriel)

Este arquivo é o **contrato** entre a camada de borda (Ryan) e a camada de serviços (Gabriel).
Fonte no código: `borda/dominio.py`. Mudou aqui, muda lá (e vice-versa).

## Árvore de tópicos MQTT

| Tópico | Quem publica | Quem consome | Retain | Conteúdo |
|---|---|---|---|---|
| `residencia/sensores/<zona>/<dispositivo>` | nós ESP32 / câmeras | decisão, logger | não | **Evento** |
| `residencia/ocorrencias/confirmada` | decisão ("Home Assistant") | **serviço do Gabriel**, logger, display | não | **Alerta** |
| `residencia/ocorrencias/resposta` | **serviço do Gabriel** (URA) | decisão, display | não | **Resposta** |
| `residencia/comandos/<zona>/<atuador>` | decisão | atuadores (sirene, refletor) | não | **Comando** |
| `residencia/status/<dispositivo>` | dispositivos, atuadores, roteador | display | sim | estado (`online`, `ligado`, `wifi: down`…) |
| `residencia/sistema/inicio` · `.../fim` | simulador | logger, decisão, display | não | metadados da simulação |

Zonas: `frente`, `entrada`, `lateral_esq`, `lateral_dir`, `fundos` (e `casa` para a sirene geral).
Atuadores: `sirene`, `refletor`.

## Evento (sensor → decisão)

```json
{
  "id": "pir_fundos-00012",
  "dispositivo": "pir_fundos",
  "tipo_dispositivo": "pir",
  "tipo": "movimento",
  "zona": "fundos",
  "intensidade": 0.82,
  "confianca": 0.82,
  "sim_t": 2703.0,
  "timestamp": "2026-11-26T14:03:11.482",
  "origem": "simulado"
}
```

- `tipo_dispositivo`: `pir` | `contato` | `camera`
- `tipo`: `movimento` (PIR) · `contato_aberto` (contato) · `pessoa` / `animal` / `movimento` (câmera)
- Campos do Relatório: `timestamp`, `zona`, `tipo`, `intensidade`, `confianca`. Extras: `id`, `dispositivo`, `origem`.
- **Campos só da simulação** (a decisão **não** os lê; servem para medir): `emitido_em`, `enviado_em`, `enviado_sim_t`, `lat_link_ms`, `sim_t`, `gt_classe`, `gt_id`.

## Alerta / ocorrência confirmada (decisão → serviços)  ← o que o Gabriel consome

```json
{
  "id": "ocorr-0004",
  "timestamp": "2026-11-26T14:03:12.010",
  "tipo": "invasao_suspeita",
  "zona": "fundos",
  "camada": "jardim",
  "severidade": "alta",
  "confianca": 0.96,
  "regra": "dois_sinais_independentes",
  "acao_tomada": ["refletor:fundos", "sirene", "notificar_proprietario"],
  "evidencias": [
    {"id": "cam_fundos-00007", "dispositivo": "cam_fundos", "tipo_dispositivo": "camera", "tipo": "pessoa", "zona": "fundos", "sim_t": 2701.0, "confianca": 0.9},
    {"id": "pir_fundos-00012", "dispositivo": "pir_fundos", "tipo_dispositivo": "pir", "tipo": "movimento", "zona": "fundos", "sim_t": 2703.0, "confianca": 0.82}
  ],
  "hash_evidencia": "0e97a56e8ed9…(sha256 das evidências)",
  "origem": "simulado"
}
```

- `severidade`: `media` (perímetro) · `alta` (jardim) · `critica` (entrada). É a "resposta por profundidade da invasão".
- `acao_tomada` inclui `notificar_proprietario`: **é o gatilho para o Asterisk ligar**.
- `hash_evidencia`: o Gabriel guarda este hash no MySQL junto com o alerta (integridade em caso de contestação).
- O template de TTS pode usar `zona`, `severidade`, `camada`, `timestamp`.

## Resposta da URA (serviços → decisão)

```json
{ "alerta_id": "ocorr-0004", "tecla": "1", "resposta": "confirmar", "timestamp": "2026-11-26T14:03:30.000" }
```

- `tecla 1` / `confirmar` → decisão liga a sirene por mais tempo.
- `tecla 2` / `ignorar` → registrado como falso alarme (insumo para ajustar sensibilidade).

## Comando (decisão → atuadores)

```json
{ "acao": "ligar", "duracao_s": 60, "alerta_id": "ocorr-0004", "motivo": "ocorrencia confirmada" }
```

## Pendências para combinar com o Gabriel

1. **Fila de notificações** durante queda de internet (item do requisito avançado): fica com ele (o lado da borda já tem fila local).
2. **Hash das evidências**: borda gera, serviços persistem. Confirmar.
3. Nomes dos campos acima: congelar a versão e só mudar combinando.
