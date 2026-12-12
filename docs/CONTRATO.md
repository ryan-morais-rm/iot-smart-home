# Contrato de dados (borda ⇄ serviços)

Este arquivo descreve a **interface** entre a camada de borda (este projeto) e uma camada de serviços.
O trabalho é em dupla, mas as partes são **independentes**: este contrato é uma **proposta** do lado da borda,
não um acordo fechado com o Gabriel. Dentro deste projeto, a camada de serviços é **simulada**
(`borda/servicos_simulados.py`) e usa exatamente esta interface. Se o Gabriel seguir o contrato, a troca é direta;
se não, basta um adaptador (ver o fim deste arquivo).
Fonte no código: `borda/dominio.py`.

## Árvore de tópicos MQTT

| Tópico | Quem publica | Quem consome | Retain | Conteúdo |
|---|---|---|---|---|
| `residencia/sensores/<zona>/<dispositivo>` | nós ESP32 / câmeras | decisão, logger | não | **Evento** |
| `residencia/ocorrencias/confirmada` | decisão ("Home Assistant") | serviços, logger, display | não | **Alerta** |
| `residencia/ocorrencias/resposta` | serviços (URA) | decisão, display | não | **Resposta** |
| `residencia/servicos/notificacao` | serviços | logger, display | não | estado da notificação (`entregue`, `enfileirada`, `sem_atendimento`) — *opcional, só para métricas* |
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

## Alerta / ocorrência confirmada (decisão → serviços)  ← o que a camada de serviços consome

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
- `hash_evidencia`: a camada de serviços guarda este hash junto com o alerta (integridade em caso de contestação). Aqui, o `ServicosSimulados` grava no SQLite.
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

## Como uma camada de serviços real se pluga (ex.: a do Gabriel)

Condição: estar na rede Docker `servicos` (ou alcançar o broker `mosquitto:1883`) e respeitar os dois tópicos acima.

1. Retirar (ou não subir) o container `servicos-sim` do `docker-compose.yml`.
2. Subir os serviços reais apontando para o mesmo broker.
3. Mínimo a implementar: assinar `residencia/ocorrencias/confirmada` → ligar para o proprietário → publicar `residencia/ocorrencias/resposta`.

Exemplo mínimo de consumidor (Python/paho):

```python
import json, paho.mqtt.client as mqtt

def on_message(c, _, msg):
    a = json.loads(msg.payload)
    print("ligar para o proprietário:", a["zona"], a["severidade"])      # aqui entraria o Asterisk (AMI/ARI) + TTS
    c.publish("residencia/ocorrencias/resposta",
              json.dumps({"alerta_id": a["id"], "tecla": "1", "resposta": "confirmar"}))

c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
c.on_message = on_message
c.connect("mosquitto", 1883); c.subscribe("residencia/ocorrencias/confirmada"); c.loop_forever()
```

Se a camada real usar outros nomes de campo ou tópicos, o caminho mais simples é um **adaptador** que assina o tópico
daqui e republica no formato dela, sem alterar a borda.
