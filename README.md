# Sistema Inteligente de Segurança Residencial — Camada de Borda

Simulação da **camada de borda** de um sistema de segurança residencial: sensores PIR, contatos magnéticos e câmeras
virtuais num terreno de 12 × 30 m com três árvores, comunicando-se por **MQTT de verdade** (Mosquitto + gateway
UDP→MQTT), com motor de decisão, atuadores (sirene e refletores), roteador virtual, display e métricas.
Tudo em **Python orientado a objetos**, empacotado com **Docker**.

> **Projeto em dupla, partes independentes.** Este repositório é a parte do **Ryan** (Sensoriamento e Borda).
> A camada de serviços (Asterisk/SIP, URA, TTS, MySQL, VPN) é a parte do **Gabriel** e **não está implementada aqui**:
> existe apenas uma **simulação mínima** (`borda/servicos_simulados.py`) para fechar a cadeia e medir a borda.
> Os limites estão detalhados em [`docs/DOCUMENTO_FINAL.md`](docs/DOCUMENTO_FINAL.md), seção 7.

![Planta do terreno](docs/planta.png)

## O problema

O terreno tem três árvores que geram movimento constante de **gatos, folhas, galhos e frutos**. Qualquer sensor os
detecta, mas eles não são invasão. O desafio é separar ameaça real de ruído ambiental, e continuar funcionando
mesmo com Wi-Fi ou internet fora.

**Objetivo medido:** taxa de falsos positivos, taxa de detecção real, latência ponta a ponta e MB/dia de vídeo.

## Como funciona

```
Mundo simulado ─► Sensores/Câmeras ─► Roteador virtual ─► Gateway (UDP→MQTT) ─► Mosquitto ─► Decisão
(gato, folha,      (PIR, contato,      (IPs, firewall,      ou MQTT direto                    │
 fruto, intruso)    câmera IP)          Wi-Fi/queda)         (câmeras)                         ▼
                                                                          ocorrência confirmada + comandos
                                                                          ▼                    ▼
                                                              Serviços (simulados)      Sirene / Refletores
                                                              histórico · TTS · URA · fila
```

A decisão só confirma uma ocorrência quando **dois sinais independentes** concordam em até 10 s
(ex.: PIR + câmera detectando "pessoa"), depois de filtrar PIR fraco nas zonas das árvores.
A resposta é escalonada em **camadas**: perímetro (média), jardim (alta) e entrada (crítica).
Diagramas completos: [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md).

## Requisitos

| Modo | Precisa de |
|---|---|
| Sem Docker (desenvolvimento, plano B) | Python 3.10+ e `pip install PyYAML` |
| Com Docker (oficial, MQTT real) | Docker e Docker Compose v2 |

## Como executar

### Modo 1 — Docker (MQTT real)

```bash
docker compose up --build
```

Sobe Mosquitto, gateway, decisão, logger, display, serviços simulados e o simulador. Roda **1 hora simulada em cerca de 30 s**.
Para acompanhar em tempo real, em outro terminal:

```bash
docker compose logs -f display      # painel: alertas, sirene/refletores, quedas de rede
docker compose logs -f ha-sim       # decisões do motor de correlação
mosquitto_sub -h localhost -t 'residencia/#' -v   # mensagens MQTT brutas (opcional)
```

Ao fim, os resultados estão em **`saida/`**. Para rodar de novo ou mudar a seed:

```bash
docker compose run --rm edge-sim
SEED=7 docker compose run --rm edge-sim
```

Para derrubar tudo: `docker compose down`.

**Home Assistant real (opcional, só como painel):**
`docker compose --profile ha up -d homeassistant` → `http://localhost:8123` → adicionar a integração **MQTT** com host `mosquitto`, porta `1883`.

### Modo 2 — Sem Docker (broker em memória)

Roda **a mesma lógica** em um processo só. Ideal para depurar e como plano B na apresentação.

```bash
pip install PyYAML
python -m borda.dryrun              # simulação completa (seed do config)
python -m borda.dryrun 7            # outra seed
python -m borda.varredura           # calibração de parâmetros → saida/varredura.md
python -m borda.planta              # regenera docs/planta.svg
python -m unittest -v               # 15 testes
```

### O que sai em `saida/`

| Arquivo | Conteúdo |
|---|---|
| `relatorio.md` / `relatorio.json` | Métricas finais: detecção, falsos positivos, latência, fila offline, vídeo |
| `eventos.jsonl` | Cópia bruta de todos os eventos e alertas (subscriber Python) |
| `historico.db` | Histórico de ocorrências (SQLite simulando o banco). Ex.: `sqlite3 saida/historico.db "select * from ocorrencias"` |
| `varredura.md` | Resultado da calibração (modo 2) |
| `EXEMPLO_*.md` | Exemplos já gerados, para consulta |

## Configuração

Tudo em [`config/terreno.yaml`](config/terreno.yaml): planta, dispositivos, rede e firewall, quedas programadas de
Wi-Fi/internet, taxas de ruído, invasões roteirizadas e parâmetros de decisão (janela de correlação, zonas de exclusão,
camadas). Variáveis de ambiente do simulador: `SEED`, `DURACAO_S`, `VELOCIDADE`.

## Estrutura do projeto

```
├─ docker-compose.yml        # 2 redes (iot / servicos), 7 serviços + HA opcional
├─ Dockerfile · requirements.txt
├─ config/                   # terreno.yaml · mosquitto.conf · homeassistant/
├─ borda/                    # código Python
│  ├─ dominio.py             # tópicos MQTT, Evento, Alerta (contrato)
│  ├─ bus.py                 # MqttBus (real) e MemoryBus (testes)
│  ├─ mundo.py               # Gato, ObjetoQueda, Intruso, Mundo (ground truth)
│  ├─ dispositivos.py        # SensorPIR, SensorContato, CameraIP, Sirene, Refletor
│  ├─ roteador.py            # IPs, firewall, Wi-Fi, queda de rede e de internet
│  ├─ transporte.py · gateway.py   # MQTT direto / UDP (MQTT-SN simplificado) → MQTT
│  ├─ decisao.py             # MotorDecisao (papel do Home Assistant), regras (Strategy)
│  ├─ servicos_simulados.py  # camada de serviços SIMULADA (histórico, TTS em texto, URA, fila)
│  ├─ metricas.py            # Logger + métricas e relatório
│  ├─ display.py · simulador.py · planta.py · varredura.py · dryrun.py
├─ tests/                    # 15 testes (unittest)
├─ docs/                     # documentação (abaixo)
└─ saida/                    # resultados
```

### Entidades (POO)

| Classe | Papel |
|---|---|
| `Dispositivo` (ABC) → `SensorPIR`, `SensorContato`, `CameraIP` | sensores com IP, enlace, fila local e transporte |
| `Atuador` (ABC) → `Sirene`, `Refletor` | saídas por relé, escutam comandos MQTT |
| `Roteador` | endereçamento, firewall entre segmentos, quedas de Wi-Fi e internet |
| `Transporte` (ABC) → `MqttTransporte`, `UdpSnTransporte` | como a mensagem chega ao broker |
| `MotorDecisao`, `RegraCorrelacao` (Strategy), `ZonaExclusao` | filtragem, correlação e resposta |
| `DisplayConsole` | painel da casa |
| `Bus` (ABC) → `MqttBus`, `MemoryBus` | MQTT real ou em memória |

## Tópicos MQTT (resumo)

| Tópico | Conteúdo |
|---|---|
| `residencia/sensores/<zona>/<dispositivo>` | eventos brutos |
| `residencia/ocorrencias/confirmada` | alerta (zona, camada, severidade, evidências, hash) |
| `residencia/ocorrencias/resposta` | tecla da URA (confirmar/ignorar) |
| `residencia/comandos/<zona>/<atuador>` | ligar sirene/refletor |
| `residencia/status/<dispositivo>` | estado (retained) |

Esquema completo e como plugar uma camada de serviços real: [`docs/CONTRATO.md`](docs/CONTRATO.md).

## Resultado de exemplo (seed 42, 1 h simulada, 3 invasões)

| Métrica | Valor |
|---|---|
| Detecção real | 3 de 3 invasões |
| Falsos positivos (alertas só de ruído) | 0 de 8 alertas |
| **Sem correlação** (todo evento vira alerta) | 81 % de falsos positivos |
| Ruído barrado | 99,4 % de 180 eventos de ruído |
| Latência evento → broker | 8,8 ms (média) · 20,2 ms (p95) |
| Wi-Fi fora (invasor 2) | alerta atrasado 40 s simulados, nenhum evento perdido |
| Vídeo estimado | ≈ 1.900 MB/dia |

Relatório completo em [`saida/EXEMPLO_relatorio.md`](saida/EXEMPLO_relatorio.md) e calibração em
[`saida/EXEMPLO_varredura.md`](saida/EXEMPLO_varredura.md).
**Leia com cuidado:** são resultados de um *modelo* (taxas de ruído e erros da câmera definidos por nós), não desempenho em campo.

## Limitações (resumo)

- **Camada de serviços do Gabriel não implementada:** sem Asterisk/SIP, URA real, áudio TTS, MySQL ou **VPN**. Há só uma simulação mínima (texto, tecla sorteada, SQLite, fila em memória). Os números da seção "Camada de serviços (SIMULADA)" do relatório **não são medições dele**.
- **MQTT-SN simplificado** (datagrama UDP próprio, não o binário do padrão).
- **Home Assistant simulado** em Python; o real é opcional e só assina tópicos.
- **Broker sem autenticação e sem TLS.**
- **Sem hardware real:** sensores e câmeras são modelos; vídeo não é gravado (MB/dia é estimado).
- **Energia/UPS não simulada.**
- **Docker não foi executado no ambiente em que o projeto foi gerado.** A lógica foi validada por 15 testes e pelo `dryrun`; o `docker compose up` é a validação final na sua máquina.

Detalhes e consequências para a avaliação: [`docs/DOCUMENTO_FINAL.md`](docs/DOCUMENTO_FINAL.md).

## Solução de problemas

| Sintoma | O que fazer |
|---|---|
| Erro de sub-rede ao subir (`Pool overlaps`) | Trocar `192.168.30.0/24` e `192.168.40.0/24` no `docker-compose.yml` |
| Simulador inicia e nada aparece no display | Aumentar `ESPERA_INICIAL_S` no compose (os serviços precisam assinar antes) |
| `Connection refused` ao broker | Aguardar o healthcheck do Mosquitto; o cliente tenta reconectar por 60 s |
| Relatório não aparece em `saida/` | Conferir o volume `./saida:/data` do serviço `logger` e as permissões da pasta |
| Quero ver só a lógica, sem Docker | `python -m borda.dryrun` |

## Documentação

| Arquivo | Conteúdo |
|---|---|
| [`docs/DOCUMENTO_FINAL.md`](docs/DOCUMENTO_FINAL.md) | Documento final: solução, resultados, atendimento ao Relatório e **limitações** |
| [`docs/ARQUITETURA.md`](docs/ARQUITETURA.md) | Diagramas e mapa *Relatório → código* |
| [`docs/CONTRATO.md`](docs/CONTRATO.md) | Tópicos, esquemas JSON e integração com uma camada de serviços real |
| [`docs/ORCAMENTO.md`](docs/ORCAMENTO.md) | Orçamento estimado (faltam os links das lojas) |
| [`docs/ROTEIRO_APRESENTACAO.md`](docs/ROTEIRO_APRESENTACAO.md) | Roteiro de 7 minutos e respostas a perguntas prováveis |
