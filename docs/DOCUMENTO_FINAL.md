# Documento final — Camada de Borda do Sistema Inteligente de Segurança Residencial

**Autor:** Ryan · **Projeto específico:** Sensoriamento e Borda · **Tecnologias:** MQTT/MQTT-SN, Home Assistant (simulado), Docker, Python (POO)

> **Escopo.** O trabalho é em dupla, mas as duas partes são **independentes**: o Gabriel desenvolve a camada de serviços
> (Asterisk/SIP, URA, TTS, MySQL, VPN) e este documento cobre a camada de **borda**. Para que a cadeia completa
> *detecção → verificação → dissuasão → registro → notificação* possa ser demonstrada, a camada de serviços foi
> **simulada em um nível mínimo** dentro deste projeto. A seção 7 lista, sem rodeios, o que isso **não** representa.

---

## 1. Problema e objetivo

Terreno de 360 m² (12 × 30 m), casa ao centro, 1,5 m de afastamento lateral e três árvores (uma na frente, duas frutíferas
nos fundos) que geram movimento constante de gatos, folhas, galhos e frutos. O desafio não é detectar movimento, e sim
**separar invasão de ruído ambiental**.

**Objetivo da borda:** detectar movimentações no terreno e distinguir, com o menor número possível de falsos positivos, uma
tentativa real de invasão dos eventos naturais, publicando os eventos de forma confiável em MQTT para que o motor de decisão
acione a dissuasão (sirene e refletores).

**Como é medido** (Relatório, seção 4): taxa de falsos positivos, taxa de detecção real, latência ponta a ponta e volume de vídeo (MB/dia).

## 2. Solução implementada

![Planta](planta.png)

Simulação em Python (POO) executada em containers Docker, com **MQTT real** (Mosquitto):

| Camada | Componentes | Natureza |
|---|---|---|
| Mundo | terreno, gatos, folhas, galhos, frutos, intrusos roteirizados (com rótulo de verdade) | simulado |
| Dispositivos | `SensorPIR`, `SensorContato`, `CameraIP`, `Sirene`, `Refletor`, `Roteador` | simulado (POO) |
| Transporte | nós → UDP (MQTT-SN simplificado) → gateway → MQTT; câmeras → MQTT direto | **real** (sockets UDP e MQTT) |
| Broker | Eclipse Mosquitto | **real** |
| Decisão | `MotorDecisao` no papel do Home Assistant | simulado em Python |
| Observação | `Logger` (JSONL), métricas, `DisplayConsole` | real (software) |
| Serviços | `ServicosSimulados` | **simulado, mínimo** (seção 7) |

Arquitetura detalhada, diagramas e o mapa *Relatório → código* estão em [`ARQUITETURA.md`](ARQUITETURA.md).
A interface entre as camadas (tópicos e esquema de eventos) está em [`CONTRATO.md`](CONTRATO.md).

### 2.1 Como o sistema separa ruído de invasão

1. **Zona de exclusão** (frente e fundos, onde estão as árvores): PIR com intensidade < 0,5 é ignorado (folha, galho e fruto são fracos).
2. **Câmera só vale como sinal se classificar "pessoa"** (gato → "animal"; confiança < 0,6 → "movimento").
3. **Dois sinais independentes** (tipos de dispositivo diferentes: PIR, câmera, contato) na mesma zona ou em zona vizinha, em até 10 s. Dois PIRs não contam.
4. **Cooldown** de 20 s por camada para não repetir alertas.
5. **Camadas** (perímetro → média, jardim → alta, entrada → crítica) definem a resposta; cada alerta leva o **hash SHA-256** das evidências.

### 2.2 Funcionamento sem internet ou energia (requisito do Relatório)

- **Wi-Fi fora:** cada nó guarda os eventos numa fila local e reenvia, em ordem, quando o enlace volta (preservando o instante original).
- **Internet fora:** a LAN continua; a decisão e a dissuasão local (sirene/refletor) não dependem da internet. Só a notificação externa fica retida (simulada, seção 7).
- **Energia:** *não simulada* (ver limitações).

## 3. Resultados da simulação (seed 42, 1 h simulada, 3 invasões)

Fonte: `saida/relatorio.md` (exemplo em `saida/EXEMPLO_relatorio.md`).

| Métrica | Valor |
|---|---|
| Invasões simuladas / detectadas | 3 / 3 (taxa de detecção real 1,00) |
| Alertas totais | 8 (7 verdadeiros, 1 por coincidência, 0 falsos) |
| **Taxa de falsos positivos** (alertas só de ruído / alertas) | 0,0 |
| Eventos brutos / de ruído | 221 / 180 |
| Ruído barrado pela correlação e zonas de exclusão | 99,4 % |
| **Sem correlação** (todo evento vira alerta) | 81,4 % de falsos positivos |
| Latência evento → broker (média / p95) | 8,8 ms / 20,2 ms (inclui latência *simulada* do enlace) |
| Atraso por fila de Wi-Fi no invasor 2 | 40 s simulados (25 eventos retidos) |
| Vídeo | ≈ 1.900 MB/dia (estimado por bitrate × tempo gravado) |

**Como interpretar:**

- O ganho relevante é a comparação **com × sem correlação** (81 % → ~0 %), que depende pouco de sorte.
- Em 12 seeds diferentes a detecção foi 3/3 e houve falsos positivos em uma delas (2 alertas), mostrando que a taxa não é sempre zero.
- Um mesmo invasor gera alertas em camadas diferentes (ex.: jardim, depois entrada): é o escalonamento por profundidade, não duplicidade acidental.
- "Tempo até o alerta = 0,0 s" no invasor 1 ocorre porque o portão já está no campo de visão da câmera e do PIR no instante em que ele surge.
- **Calibração:** `saida/varredura.md` varre janela de correlação × intensidade mínima do PIR. Neste modelo a detecção ficou em 100 % em toda a grade e a **janela** foi a alavanca que importou (coincidências com ruído crescem com janelas longas).

> **Ressalva obrigatória:** os resultados valem para o **modelo** (taxas de ruído e erros do classificador definidos em
> `config/terreno.yaml` e `borda/dispositivos.py`). A detecção de 100 % reflete as premissas do modelo e **não** é
> desempenho esperado em campo.

## 4. Atividades do projeto específico (Ryan)

| # | Atividade | Situação |
|---|---|---|
| 1 | Levantar e catalogar preços | Feito com as faixas do Relatório (`ORCAMENTO.md`). **Pendente:** links reais das lojas |
| 2 | Posicionar dispositivos na planta, com atenção às árvores | Feito: `config/terreno.yaml`, `planta.svg/png` |
| 3 | Programar (de modo abstrato) o firmware dos nós | Feito como abstração: `SensorPIR`, `SensorContato`, `UdpSnTransporte`. **Não há firmware ESP32 real** |
| 4 | Gateway MQTT-SN e broker Mosquitto | Feito, com MQTT-SN **simplificado** (seção 8) |
| 5 | Home Assistant: entidades, zonas de exclusão, correlação | Feito em Python (`decisao.py`); HA real opcional só como painel |
| 6 | Habilitar e calibrar detecção de pessoa | Feito no modelo da câmera + varredura de parâmetros |
| 7 | Esquema de evento e tópicos | Feito (`CONTRATO.md`) como **interface proposta**; não foi acordado com o Gabriel |
| 8 | Teste de invasão e taxa de falsos positivos | Feito: 3 invasões roteirizadas + ruído, relatório automático |
| 9 | Registrar medições finais | Automático em `saida/` (relatório, JSONL, histórico, varredura) |

## 5. Requisitos do Relatório da professora

| Requisito | Atendimento |
|---|---|
| Fluxo mínimo (3+ tecnologias): MQTT/MQTT-SN + Home Assistant + Asterisk/TTS | MQTT/MQTT-SN ✔ (simplificado) · Home Assistant ◐ (papel simulado) · Asterisk/TTS ✖ (**simulados**) |
| Avançado: zonas em camadas | ✔ |
| Avançado: detecção de pessoa por imagem | ✔ (modelo estatístico, sem imagens reais) |
| Avançado: hash/carimbo nas evidências | ✔ gerado e gravado no histórico; sem carimbo de tempo confiável externo |
| Avançado: fila local sem internet/energia | ◐ fila de eventos nos nós e de notificações (simulada) ✔ · energia/UPS ✖ |
| Ambiente Docker integrando Mosquitto, gateway, HA, Asterisk, MySQL | ◐ Mosquitto, gateway, decisão, logger, display, serviços simulados · **sem Asterisk e sem MySQL** |
| Rede: VLAN IoT, firewall, sem rota para a internet | ◐ modelada no `Roteador` e em redes Docker separadas; **sem VLAN física** |
| Simulação de invasão ponta a ponta com medições | ✔ (com a ressalva da seção 7) |

## 6. Como reproduzir

Ver [`../README.md`](../README.md): `python -m borda.dryrun` (sem Docker) ou `docker compose up --build`; testes com `python -m unittest -v`.

## 7. Limitações em relação à parte do Gabriel (camada de serviços)

A parte do Gabriel foi definida como independente e **não é executada neste projeto**. O que existe aqui é um
substituto mínimo, `borda/servicos_simulados.py`, que só usa a interface de `CONTRATO.md`.

| Componente da camada de serviços (Relatório) | O que existe neste projeto | O que **não** pode ser afirmado |
|---|---|---|
| Asterisk (PBX/SIP) em container, chamada via AMI/ARI | Nada. Uma função imprime "ligando…" | Que há telefonia, SIP, RTP ou qualquer ligação real |
| URA (confirmar / ignorar por tecla) | A tecla é **sorteada** com seed fixa (50–80 % de "confirmar") | Que a URA foi construída ou testada; a "taxa de confirmação" não é medida |
| TTS (Festival/eSpeak) | Apenas o **texto** do template, impresso no console | Que há áudio gerado |
| MySQL, tabelas e política de retenção | **SQLite** local (`saida/historico.db`), uma tabela | Modelagem de produção, usuários, acesso só pela rede interna, retenção, backups |
| Serviço de integração (HA → Asterisk/MySQL) | Reduzido ao próprio `ServicosSimulados` | Integração real com Asterisk |
| **Fila de notificações** em queda de internet | Fila em memória que reenvia quando a internet volta (perde-se se o processo cair) | Que a fila seja persistente ou tenha sido validada com telefonia real |
| Tentativas de reenvio quando ninguém atende | Simulado com probabilidade de atendimento (80 %) | A **taxa de atendimento** do Gabriel |
| **VPN** (WireGuard/OpenVPN), acesso remoto seguro | **Nenhum código nem container.** Item inteiramente ausente | Qualquer acesso remoto, túnel, criptografia de acesso ou disponibilidade de VPN |
| Mini-PC e no-break (UPS) | Nada. Energia não é simulada | Autonomia em queda de energia |
| Persistência do hash das evidências | O hash é gerado pela borda e gravado no SQLite | Integridade com carimbo de tempo confiável ou assinatura |
| Métricas do Gabriel: tempo de notificação, taxa de atendimento, uptime da VPN | A seção "Camada de serviços (SIMULADA)" do relatório traz números do **modelo** | Que esses números sejam medições. **Não devem ser apresentados como resultado do Gabriel** |

**Consequências para a avaliação:**

1. O requisito mínimo de 3 tecnologias fica **parcialmente** coberto por esta parte isolada (MQTT/MQTT-SN e decisão; Asterisk/TTS apenas simulados).
2. O "tempo até a notificação" mostrado (≈ 1 ms de disparo; atraso de até ~60 s simulados pela fila) mede a **lógica de fila do simulador**, não uma ligação.
3. **Interface proposta, não acordada.** Se o Gabriel usar tópicos ou campos diferentes, será necessário um adaptador (`CONTRATO.md`, última seção). A borda não precisa mudar.
4. **Integração real não testada.** Nenhum teste foi feito com Asterisk ou VPN de verdade. O caminho está descrito, mas **não validado**.
5. **Segurança da cadeia completa:** a autenticação do broker, o TLS e o acesso remoto seguro (previstos no Relatório) não estão atendidos.

## 8. Demais limitações desta parte (borda)

- **Sem hardware.** Sensores e câmeras são modelos. Não há firmware ESP32, consumo de bateria, alcance real do Wi-Fi 2,4 GHz nem interferência.
- **MQTT-SN simplificado:** datagrama UDP próprio (`PUBLISH\n<tópico>\n<json>`), não o binário do padrão. Evolução: gateway Eclipse Paho/RSMB.
- **Home Assistant simulado.** A decisão é Python; o HA real (`--profile ha`) só assina tópicos como painel. Se a professora exigir o HA como decisor, as regras de `decisao.py` precisam virar automações YAML.
- **Broker anônimo e sem TLS** (o Relatório prevê usuário/senha e 8883).
- **Modelo de ruído e de câmera** definidos por nós; sem imagens reais e sem calibração em campo.
- **Vídeo não é gravado:** MB/dia é estimado por bitrate × tempo de gravação.
- **Latências** incluem uma componente simulada do enlace; não são medidas de rede real.
- **Tempo simulado** (1 h ≈ 30 s reais).
- **Docker:** o `docker-compose.yml` e o cliente MQTT real foram escritos e a lógica foi validada com 15 testes e o modo `dryrun`
  (broker em memória, mais um teste real de UDP → gateway). Neste ambiente de desenvolvimento **não foi possível executar o compose contra o Mosquitto**; a primeira execução em máquina com Docker é a validação final.

## 9. Trabalho futuro

1. Integrar com a camada real do Gabriel (ou dobrar o escopo e implementar Asterisk/URA/TTS e MySQL aqui).
2. VPN (WireGuard) com acesso ao painel e ao histórico.
3. MQTT-SN binário real e autenticação/TLS no Mosquitto.
4. Automações no Home Assistant real, substituindo `decisao.py`.
5. Protótipo físico com um ESP32 + PIR para calibrar o modelo de ruído.
6. Carimbo de tempo confiável (RFC 3161) para as evidências.
