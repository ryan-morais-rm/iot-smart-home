# Arquitetura

## Visão geral

```mermaid
flowchart LR
  subgraph IoT["Rede IoT 192.168.30.0/24 (este projeto)"]
    direction LR
    W["Mundo simulado<br/>gato · folha · galho · fruto · intruso"]
    PIR["Sensores PIR / contato<br/>(nós ESP32 virtuais)"]
    CAM["Câmeras IP virtuais"]
    RT["Roteador virtual<br/>IPs · firewall · Wi-Fi · fila"]
    GW["Gateway MQTT-SN<br/>UDP → MQTT"]
    HA["Motor de decisão<br/>(papel do Home Assistant)"]
    ACT["Atuadores<br/>sirene · refletores"]
    LOG["Logger + Métricas"]
    DSP["Display (console)"]
  end
  BR(("Broker<br/>Mosquitto"))
  subgraph SV["Rede de serviços 192.168.40.0/24 (SIMULADA aqui)"]
    STUB["Serviços simulados<br/>histórico SQLite · TTS em texto · URA sorteada · fila"]
  end
  W --> PIR & CAM
  PIR -- "UDP (MQTT-SN)" --> RT --> GW --> BR
  CAM -- "MQTT" --> RT
  RT -.-> BR
  BR -- "sensores/#" --> HA
  HA -- "ocorrencias/confirmada" --> BR
  HA -- "comandos/#" --> BR --> ACT
  BR --> STUB
  STUB -- "ocorrencias/resposta" --> BR
  BR --> LOG & DSP
```

![Planta do terreno](planta.png)

_Planta gerada por `python -m borda.planta` (SVG em `docs/planta.svg`)._

O que é **de verdade**: Mosquitto, MQTT (paho), UDP entre nós e gateway, containers Docker, redes Docker separadas.
O que é **simulado em Python (POO)**: terreno, atores, sensores, câmeras, roteador, atuadores, display.

## Sequência de uma invasão

```mermaid
sequenceDiagram
  participant I as Invasor (mundo)
  participant P as PIR / Câmera / Contato
  participant G as Gateway
  participant B as Broker
  participant D as Decisão (HA)
  participant S as Serviços (simulados)
  participant A as Atuadores
  I->>P: entra no campo de visão
  P->>G: evento (UDP)  /  câmera → MQTT direto
  G->>B: publica residencia/sensores/<zona>/<disp>
  B->>D: evento
  Note over D: filtra (zona de exclusão, câmera≠pessoa)<br/>correlaciona 2 sinais independentes em 10 s
  D->>B: ocorrencias/confirmada (com hash)
  D->>B: comandos/<zona>/refletor e sirene
  B->>A: ligar
  B->>S: ocorrência → chamada TTS/URA
  S->>B: ocorrencias/resposta (tecla 1 ou 2)
  B->>D: confirmar → sirene prolongada
```

## Camadas de decisão (requisito avançado)

| Camada | Zonas | Severidade | Resposta |
|---|---|---|---|
| perímetro | lateral_esq, lateral_dir | média | refletor da zona + notificação |
| jardim | frente, fundos | alta | refletor + sirene + notificação |
| entrada | entrada | crítica | refletor + sirene + notificação |

## Como o sistema separa ruído de invasão

1. **Zona de exclusão** (`frente`, `fundos`, onde ficam as árvores): PIR com intensidade < 0,5 é ignorado (folha, galho e fruto são fracos).
2. **Câmera só vale se detectar "pessoa"** (gato = "animal"; abaixo de 0,6 de confiança vira "movimento").
3. **Dois sinais independentes** (tipos de dispositivo diferentes) na mesma zona ou vizinha, em até 10 s.
4. **Cooldown** por camada para não repetir o alerta.

## Mapa: Relatório da professora → onde está no projeto

| Item do Relatório | Onde |
|---|---|
| Tópicos `residencia/sensores/<zona>/<dispositivo>` | `dominio.py`, `docs/CONTRATO.md` |
| Sensor PIR, contato magnético, câmera IP | `dispositivos.py` (`SensorPIR`, `SensorContato`, `CameraIP`) |
| ESP32 publicando via MQTT-SN | `transporte.py` (`UdpSnTransporte`) — *simplificado, ver README* |
| Gateway MQTT-SN (UDP → MQTT) | `gateway.py` |
| Broker Mosquitto | `docker-compose.yml`, `config/mosquitto.conf` |
| Home Assistant (motor de decisão) | `decisao.py` (simulado) + container opcional `homeassistant` |
| Subscriber Python que loga eventos | `metricas.py` (`Logger`) → `saida/eventos.jsonl` |
| Zonas de exclusão | `decisao.py` (`ZonaExclusao`), `config/terreno.yaml` |
| Regra de correlação (2 sinais, janela) | `decisao.py` (`DoisSinaisIndependentes`) |
| Detecção de pessoa nas câmeras | `dispositivos.py` (`CameraIP`) |
| Sirene e refletor por relé | `dispositivos.py` (`Sirene`, `Refletor`) |
| VLAN IoT 192.168.30.0/24, firewall, sem rota p/ internet | `roteador.py`, `docker-compose.yml` |
| Fila local / funcionar sem internet | `dispositivos.py` (`Dispositivo.fila`), queda de Wi-Fi em `terreno.yaml` |
| Zonas em camadas (avançado) | `decisao.py`, `terreno.yaml` (`camadas`) |
| Hash nas evidências (avançado) | `decisao.py` (`hash_evidencia`) |
| Medições: falsos positivos, detecção, latência, MB/dia | `metricas.py` → `saida/relatorio.md` |
| Calibração de parâmetros | `varredura.py` → `saida/varredura.md` |
| Asterisk/URA/TTS, MySQL, fila de notificações (parte do Gabriel) | **só simulados** em `servicos_simulados.py` (ver `DOCUMENTO_FINAL.md`) |
| VPN / acesso remoto (parte do Gabriel) | **não implementado** |
| Planta 12×30 m, 3 árvores | `terreno.yaml`, `planta.py` → `docs/planta.svg`, `simulador.py` (`planta_ascii`) |
