# Sistema Inteligente de Segurança Residencial — Camada de Borda (Ryan)

Simulação da **borda** do sistema descrito no *Relatório de Abordagem*: sensores PIR, contatos magnéticos e
câmeras virtuais num terreno de 12 × 30 m com três árvores; rede MQTT/MQTT-SN **de verdade** (Mosquitto +
gateway UDP→MQTT); motor de decisão no papel do Home Assistant; atuadores (sirene/refletores), display,
roteador e métricas. Tudo em Python orientado a objetos, empacotado em Docker.

> **Objetivo medido** (Relatório, seção 4): taxa de falsos positivos, taxa de detecção real, latência
> ponta a ponta e MB/dia de vídeo. O simulador gera tudo isso em `saida/relatorio.md`.

## Como rodar

### 1. Sem Docker (desenvolvimento e plano B de apresentação)
```bash
pip install PyYAML          # único requisito neste modo
python -m borda.dryrun      # roda tudo em um processo, com broker em memória
python -m unittest -v       # 12 testes
```

### 2. Com Docker (o caminho oficial: MQTT real)
```bash
docker compose up --build   # sobe tudo e roda 1 h simulada em ~30 s
```
Acompanhe o painel: `docker compose logs -f display` · decisões: `docker compose logs -f ha-sim`.
Relatório final em **`saida/relatorio.md`** (e `.json`; cópia bruta dos eventos em `saida/eventos.jsonl`).

Rodar de novo: `docker compose run --rm edge-sim`. Outra seed: `SEED=7 docker compose run --rm edge-sim`.
Home Assistant real (opcional, painel): `docker compose --profile ha up -d homeassistant` → `http://localhost:8123`
(adicionar a integração MQTT com host `mosquitto`).

Ver mensagens ao vivo: `mosquitto_sub -h localhost -t 'residencia/#' -v`.

Se a sub-rede `192.168.30.0/24` conflitar com a sua rede local, troque no `docker-compose.yml`.

## Entidades (POO)

| Classe | Arquivo | Papel |
|---|---|---|
| `Dispositivo` (ABC) → `SensorPIR`, `SensorContato`, `CameraIP` | `dispositivos.py` | sensores com IP, enlace, fila local e transporte |
| `Atuador` (ABC) → `Sirene`, `Refletor` | `dispositivos.py` | saídas por relé, escutam comandos MQTT |
| `Roteador` | `roteador.py` | endereçamento, firewall, Wi-Fi/Ethernet, quedas e perdas |
| `Transporte` (ABC) → `MqttTransporte`, `UdpSnTransporte` | `transporte.py` | como a mensagem chega ao broker |
| `GatewayMqttSn` | `gateway.py` | UDP → MQTT |
| `Mundo`, `Ator` → `Gato`, `ObjetoQueda`, `Intruso` | `mundo.py` | verdade do terreno (ground truth) |
| `MotorDecisao`, `RegraCorrelacao` (Strategy), `ZonaExclusao` | `decisao.py` | papel do Home Assistant |
| `DisplayConsole` | `display.py` | painel da casa |
| `Logger`, `MetricasColetor` | `metricas.py` | subscriber + relatório |
| `Bus` (ABC) → `MqttBus`, `MemoryBus` | `bus.py` | MQTT real ou em memória (testes) |
| `ServicoNotificacaoStub` | `servicos_stub.py` | **placeholder** do Asterisk/URA/TTS do Gabriel |

Documentação: [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) · [`docs/CONTRATO.md`](docs/CONTRATO.md) ·
[`docs/ORCAMENTO.md`](docs/ORCAMENTO.md) · [`docs/ROTEIRO_APRESENTACAO.md`](docs/ROTEIRO_APRESENTACAO.md).
Todos os parâmetros (planta, sensores, taxas de ruído, janela de correlação) estão em
[`config/terreno.yaml`](config/terreno.yaml).

## O que é real e o que é simulado (seja transparente na apresentação)

| Real | Simulado |
|---|---|
| Broker Mosquitto, MQTT (paho), UDP entre nós e gateway | Terreno, atores, PIR, contato, câmera, roteador, atuadores |
| Containers e redes Docker separadas (iot × serviços) | Tempo (1 h simulada ≈ 30 s reais) |
| Persistência dos eventos (JSONL) e relatório | Classificador de pessoa da câmera (modelo estatístico) |

### Simplificações assumidas (ajustes feitos para o caminho mais fácil)

1. **Home Assistant**: a decisão roda em Python (`decisao.py`). O HA real é opcional e só assina os tópicos.
   *Confirme com a professora se o HA precisa ser o decisor.* Se precisar, as regras de `decisao.py`
   viram automações YAML; os tópicos e o contrato não mudam.
2. **MQTT-SN**: datagrama UDP simplificado (`PUBLISH\n<topico>\n<json>`), não o binário do padrão.
   Evolução: trocar `gateway` por Eclipse Paho/RSMB e o `UdpSnTransporte` por um cliente MQTT-SN real.
3. **Broker sem autenticação e sem TLS** (Relatório prevê usuário/senha e 8883). Para ativar:
   `mosquitto_passwd`, `allow_anonymous false` e credenciais em `MqttBus`.
4. **Serviços do Gabriel**: `servicos-stub` apenas imprime a "ligação" e responde a tecla da URA.
5. **MB/dia de vídeo** é calculado (bitrate × segundos gravados por detecção), não gravado de fato.

### Correções feitas em relação aos documentos originais

- **Esquema de evento unificado**: os dois documentos divergiam (`intensidade` × `confiança`). Agora o evento tem ambos, mais `id`, `dispositivo` e `origem`.
- **"Falso positivo" tinha duas definições opostas.** Agora: *taxa de falsos positivos* = alertas gerados só por ruído; *taxa de descarte de ruído* = ruído barrado pela correlação. Há ainda "alerta por coincidência" (um sinal do invasor + um de ruído).
- **Tópicos que faltavam**: ocorrência confirmada, resposta da URA, comandos e status.
- **Lacuna do Relatório**: funcionamento sem internet → fila local nos nós + queda de Wi-Fi programada.
- **Requisitos avançados** com dono: camadas e fila local (Ryan); hash gerado na borda, persistido pelo Gabriel.

## Suas atividades (Projeto Específico — Ryan) → status

| # | Atividade | Status |
|---|---|---|
| 1 | Catalogar preços | `docs/ORCAMENTO.md` pronto; **falta anexar links das lojas** |
| 2 | Planta e posicionamento | `config/terreno.yaml` + planta ASCII; **falta desenhar a planta gráfica** para o relatório |
| 3 | Firmware ESP32 (MQTT-SN) | abstraído em `SensorPIR`/`SensorContato` + `UdpSnTransporte` |
| 4 | Gateway MQTT-SN e Mosquitto | `gateway.py` + compose |
| 5 | Home Assistant: entidades, zonas, correlação | `decisao.py` (+ HA opcional) |
| 6 | Detecção de pessoa na câmera | `CameraIP` |
| 7 | Esquema de evento com o Gabriel | `docs/CONTRATO.md` — **falta fechar com ele** |
| 8 | Teste de invasão e taxa de FP | 3 invasões roteirizadas + `relatorio.md` |
| 9 | Registrar medições | automático em `saida/` |

## Próximos passos sugeridos

1. Fechar o `CONTRATO.md` com o Gabriel e trocar o `servicos-stub` pelo serviço dele.
2. Rodar `docker compose up --build` na sua máquina e conferir (veja a nota abaixo).
3. Preencher links no orçamento e exportar a planta gráfica.
4. Varrer parâmetros (janela de correlação, `min_intensidade_pir`, `limiar_pessoa`) e mostrar a troca falso positivo × detecção.
5. Se sobrar tempo: MQTT-SN binário real e autenticação no broker.

> **Estado de validação:** a lógica (dispositivos, roteador, decisão, fila offline, métricas, UDP→gateway) está coberta por
> 12 testes e pelo `dryrun`, executados com sucesso. O `docker-compose.yml` e o cliente MQTT real (`MqttBus`)
> foram escritos mas **não foram executados contra um broker** no ambiente em que o projeto foi gerado. Se algo falhar no
> primeiro `docker compose up`, o mais provável é detalhe de rede/versão; me envie o log.
