# PROJETO DE REDES CONVERGENTES
## Sistema Inteligente de Segurança Residencial Integrado

---

### Sumário Executivo
Este documento apresenta o projeto de engenharia completo para implantação de um **Sistema Inteligente de Segurança Residencial**, desenvolvido sob os preceitos de **Redes Convergentes**, integrando sensoriamento IoT, transmissão de voz sobre IP (VoIP/SIP), orquestração de eventos, visão computacional com inteligência artificial, bancos de dados relacionais e infraestrutura de rede resiliente e tolerante a falhas.

O projeto resolve o desafio prático de monitoramento em um terreno de **360 m² (12 m × 30 m)** com residência centralizada, suprimindo falsos positivos causados por folhagens, galhos, frutos e animais domésticos em três árvores específicas, garantindo detecção precisa, dissuasão escalonada e comunicação autônoma em caso de incidentes.

---

## 1. Análise do Cenário, Zoneamento e Mitigação de Falsos Positivos

### 1.1 Características Físicas do Terreno
- **Dimensões do Terreno:** 12,00 m de largura × 30,00 m de comprimento ($360\text{ m}^2$).
- **Posição da Residência:** Construção centralizada com recuo lateral de $1,50\text{ m}$ em ambos os lados (dimensões estimadas da casa: $9,00\text{ m} \times 16,00\text{ m}$, totalizando $144\text{ m}^2$ de projeção construída).
- **Recuo Frontal:** Aproximadamente $8,00\text{ m}$ até o portão principal da rua.
- **Recuo de Fundos:** Aproximadamente $6,00\text{ m}$ até o muro posterior.
- **Obstáculos Vegetais Críticos:**
  1. **Árvore 1 (Frente - Centro):** Copa projetada na entrada, sombreamento variável, queda de folhas e movimentação provocada por vento e pássaros.
  2. **Árvore 2 (Fundos - Centro):** Frutífera com queda periódica de frutos e atração de morcegos e pequenos pássaros.
  3. **Árvore 3 (Fundos - Esquerda):** Frutífera junto à divisa lateral e muro dos fundos, rota natural de passagem de gatos e pequenos animais.

```
       PLANTILHA ESQUEMÁTICA DO TERRENO (12m x 30m - 360m²)
+------------------------------------------------------------------+  [0m]
|                       MURO DOS FUNDOS (12m)                      |
|  [Árvore 3] (Frutífera)                   [Árvore 2] (Frutífera) |
|  (Passagem de gatos)                       (Queda de frutos)     |
|                                                                  |
|                         QUINTAL DOS FUNDOS                       |
|  +------------------------------------------------------------+  |  [6m]
|  | Câmera 04 (PTZ)                      Câmera 03 (PoE Bullet)|  |
|C |                                                            |C |
|O |                    RESIDÊNCIA CENTRAL                      |O |
|R |                      (9m x 16m = 144m²)                    |R |
|R |                                                            |R |
|E |   [Quadro Central: Mini PC Servidor / Switch PoE / UPS]    |E |
|D |                                                            |D |
|O |   Recuo Lateral: 1.5m                       Recuo: 1.5m    |O |
|R |                                                            |R |
|  | Câmera 02 (PoE Bullet)               Câmera 01 (PoE Turret)|  |
|  +------------------------------------------------------------+  |  [22m]
|                                                                  |
|                        JARDIM FRONTAL                            |
|                          [Árvore 1]                              |
|                   (Movimento Vento / Aves)                       |
|                                                                  |
|                        PORTÃO E MURO FRONTAL                     |
+------------------------------[PORTÃO]----------------------------+  [30m]
                                  RUA
```

### 1.2 Estratégia de Filtragem e Eliminação de Falsos Positivos
Sensores convencionais de movimento (PIR simples ou detecção de movimento baseada em pixel em câmeras antigas) são inviáveis neste cenário devido ao balanço contínuo de galhos e passagem de gatos. A solução adota uma abordagem de **defesa em profundidade com validação cruzada**:

1. **Visão Computacional Edge com IA (Frigate NVR + Google Coral Edge TPU):**
   - As câmeras IP enviam stream RTSP para o Frigate NVR.
   - O processamento de inferência em tempo real roda modelos neurais (MobileNet/YOLO) calibrados exclusivamente para classes: `person` (pessoa), `car` (veículo) e `bicycle` (bicicleta).
   - Gatos, cães, árvores, folhas oscilantes e frutos caindo são descartados no nível de frame antes de gerar qualquer gatilho ou evento de alerta.
   - Aplicação de **Zonas de Oclusão (Masks)** nas copas das árvores e **Zonas de Passagem Obrigatória (Tripwires)** no topo dos muros e portões.

2. **Sensores de Barreira Infravermelha Ativa (IVA) Multifeixe no Perímetro Superior:**
   - Nos muros perimetrais (frente, laterais e fundos), instalam-se sensores de barreira IVA com duplo/quádruplo feixe sincronizado e tecnologia anti-bloqueio.
   - O disparo exige a interrupção simultânea dos feixes paralelos, impedindo que pássaros isolados, folhas voando ou gatos caminhando no topo do muro gerem falsos alarmes.

3. **Sensores PIR Externos de Dupla Tecnologia (PIR + Micro-ondas com Pet Immunity):**
   - Nos corredores laterais de 1,5 m de largura, são empregados sensores que combinam detecção térmica infravermelha com efeito Doppler de micro-ondas.
   - Imunidade a animais domésticos de até 20 kg (Pet Immune), evitando disparos por gatos nos corredores.

---

## 2. Relação de Equipamentos, Especificações Técnicas e Orçamento (BOM)

A tabela a seguir consolida os equipamentos necessários, sua alimentação elétrica, meio de transmissão, custos médios de mercado no Brasil e links de referência comercial.

| Item | Equipamento / Modelo | Descrição Técnica | Qtd | Meio / Protocolo | Alimentação | Preço Unit. (R$) | Preço Total (R$) | Referência / Link de Mercado |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| **01** | Câmera IP Bullet Intelbras VIP 3430 B | Resolução 4MP, Lente 2.8mm, IR 30m, PoE 802.3af, H.265+, ONVIF, IP67 | 3 | Ethernet / RTSP / ONVIF | PoE (802.3af) | R$ 420,00 | R$ 1.260,00 | [Intelbras VIP 3430 B](https://www.intelbras.com/pt-br/camera-bullet-ip-4-mp-vip-3430-b) |
| **02** | Câmera IP PTZ Hikvision DarkFighter DS-2DE4225IW-DE | PTZ 2MP, Zoom Óptico 25x, Auto-Tracking com classificação humana/veículo, IR 100m, IP66 | 1 | Ethernet / RTSP / ONVIF | PoE+ (802.3at) | R$ 1.950,00 | R$ 1.950,00 | [Hikvision PTZ DS-2DE4225](https://www.hikvision.com/pt-br/products/IP-Products/PTZ-Cameras/Pro-Series/ds-2de4225iw-de/) |
| **03** | Sensor Barreira IVA Duplo Feixe Intelbras IVA 3070 X | Barreira infravermelha de longo alcance (70m), 2 feixes sincronizados | 4 pares | Cabeamento Alarme / Contato Seco | 12V DC (Nobreak) | R$ 130,00 | R$ 520,00 | [Intelbras IVA 3070 X](https://www.intelbras.com/pt-br/sensor-de-barreira-infravermelho-passivo-iva-3070-x) |
| **04** | Sensor PIR Externo Dupla Tecnologia Intelbras IVP 7000 EX | PIR + Micro-ondas 10.525GHz, Pet Immunity até 20kg, proteção IP65 | 2 | Zigbee 3.0 / Contact | Bateria CR123A (3 anos) | R$ 180,00 | R$ 360,00 | [Intelbras IVP 7000 EX](https://www.intelbras.com/pt-br/sensor-infravermelho-passivo-ivp-7000-ex) |
| **05** | Módulo de Entrada Digital / Relé ESP32 IoT (Custom) | Microcontrolador ESP32 Ethernet/Wi-Fi para leitura dos sensores IVA e envio MQTT/MQTT-SN | 2 | Ethernet / MQTT | PoE / 5V DC | R$ 75,00 | R$ 150,00 | [ESP32 WT32-ETH01 Ethernet](https://www.makerhero.com/produto/modulo-esp32-ethernet-wt32-eth01/) |
| **06** | Caixa de Som IP Corneta SIP Fanvil PA2S + Driver 30W | Gateway de Interfonia e Áudio SIP, saída para corneta externa 30W, 110 dB | 1 | Ethernet / SIP / RTP | PoE / 12V DC | R$ 780,00 | R$ 780,00 | [Fanvil PA2S SIP Paging](https://www.fanvil.com/products/p4/intercom/20210928/5021.html) |
| **07** | Refletor LED RGBW 50W com Relé Inteligente Zigbee | Holofote de alta intensidade com modos: iluminação de cortesia e estroboscópio dissuasivo | 3 | Zigbee 3.0 | 110V/220V AC (Nobreak) | R$ 110,00 | R$ 330,00 | [Sonoff ZBMINI / Refletor 50W](https://sonoff.tech/product/diy-smart-switches/zbmini/) |
| **08** | Mini PC Servidor de Aplicações Intel N100 | Processador Intel Alder Lake-N N100 (4 cores), 16GB DDR5, SSD NVMe 512GB (OS/Docker) | 1 | Gigabit Ethernet | 12V DC via Nobreak | R$ 1.150,00 | R$ 1.150,00 | [Mini PC Intel N100](https://pt.aliexpress.com/item/1005005869324888.html) |
| **09** | Acelerador de IA Google Coral Edge TPU USB | Coprocessador de inferência de ML de alta performance (4 TOPS @ 0.5W) | 1 | USB 3.0 | Barramento USB | R$ 520,00 | R$ 520,00 | [Google Coral USB Accelerator](https://coral.ai/products/accelerator/) |
| **10** | Disco Rígido Especial para CFTV WD Purple 4TB | HDD 3.5" SATA III 5400RPM, 64MB Cache, gravação contínua 24/7 AllFrame | 1 | SATA III (Dock USB 3.0) | 12V DC via Nobreak | R$ 680,00 | R$ 680,00 | [WD Purple 4TB CFTV](https://www.westerndigital.com/pt-br/products/internal-drives/wd-purple-sata-hdd) |
| **11** | Switch Gerenciável 8 Portas PoE+ Gigabit TP-Link TL-SG108PE | 4 Portas PoE+ (64W budget), suporte a 802.1Q VLAN, QoS, IGMP Snooping | 1 | Ethernet Gigabit | 110V/220V AC (Nobreak) | R$ 410,00 | R$ 410,00 | [TP-Link TL-SG108PE](https://www.tp-link.com/br/business-networking/easy-smart-switch/tl-sg108pe/) |
| **12** | Roteador / Firewall de Borda Mikrotik hEX S (RB760iGS) | Roteador com suporte a VLANs, WireGuard, Dual WAN Failover, Hardware NAT | 1 | Ethernet Gigabit / SFP | 12V-24V DC (Nobreak) | R$ 450,00 | R$ 450,00 | [Mikrotik hEX S](https://mikrotik.com/product/hex_s) |
| **13** | Modem 4G LTE USB / Ethernet Failover (Huawei E3372) | Conexão de contingência de dados celulares para contingência de rede | 1 | USB / NCM / PPP | Barramento USB | R$ 190,00 | R$ 190,00 | [Modem USB 4G Huawei](https://consumer.huawei.com/en/) |
| **14** | Nobreak Senoidal Intelbras DNB 1.5 kVA TW | Nobreak com saída senoidal pura, 1500VA, fator de potência 0.7, autonomia extendida | 1 | Entrada 110V/220V AC | Rede Elétrica / Bateria | R$ 1.450,00 | R$ 1.450,00 | [Intelbras DNB 1.5 kVA](https://www.intelbras.com/pt-br/nobreak-senoidal-dnb-15-kva-tw) |
| **15** | Bateria Estacionária Externa 12V 45Ah Freedom | Bateria selada para expansão de autonomia do nobreak (garante > 8 horas) | 1 | Conector de Bateria DC | 12V DC | R$ 490,00 | R$ 490,00 | [Bateria Freedom DF700](https://www.freedom.ind.br/) |
| **16** | Coordenador Zigbee 3.0 Sonoff Dongle Plus-E | Antena externa, baseada no chip EFR32MG21, integração total Home Assistant | 1 | USB 2.0 | Barramento USB | R$ 140,00 | R$ 140,00 | [Sonoff Zigbee Dongle-E](https://sonoff.tech/product/diy-smart-switches/sonoff-zigbee-3-0-usb-dongle-plus-e/) |
| **Total Estimado** | — | — | — | — | — | — | **R$ 10.310,00** |

---

## 3. Arquitetura de Rede e Convergência de Protocolos

### 3.1 Segmentação Lógica em VLANs (IEEE 802.1Q)
A convergência de voz, vídeo, telemetria IoT e dados críticos sobre um mesmo meio físico exige segmentação para evitar tempestades de broadcast, saturação por streaming RTSP e violações de segurança caso uma câmera externa seja violada:

```
+----------------------------------------------------------------------------------------------------+
|                                    ROTEADOR DE BORDA (MIKROTIK hEX S)                              |
|   WAN 1: Fibra Óptica GPON (PPPoE)  <--->  WAN 2: Modem 4G LTE Failover Automático                 |
|   Firewall Stateful + NAT + Servidor WireGuard VPN (Porta UDP 51820)                               |
+-------------------------------------------------+--------------------------------------------------+
                                                  | Tronco 802.1Q (Trunk)
                                                  v
+----------------------------------------------------------------------------------------------------+
|                              SWITCH GERENCIÁVEL PoE+ (TP-LINK TL-SG108PE)                           |
+-------------------+--------------------+--------------------+--------------------+-----------------+
| VLAN 10 (MGMT)    | VLAN 20 (CFTV)     | VLAN 30 (IoT)      | VLAN 40 (VoIP)     | VLAN 99 (VPN)   |
| 192.168.10.0/24   | 192.168.20.0/24    | 192.168.30.0/24    | 192.168.40.0/24    | 10.10.99.0/24   |
| Servidor Docker,  | Câmeras IP Bullet, | ESP32 Sensores,    | PBX Asterisk,      | Clientes Móveis |
| Switch, Roteador  | Câmera PTZ         | Relés Zigbee/WiFi  | Corneta SIP Fanvil | dos Moradores   |
| (Isolada da WAN)  | (Sem acesso WAN)   | (Isolada da WAN)   | (QoS DSCP EF - 46) | (Acesso Seguro) |
+-------------------+--------------------+--------------------+--------------------+-----------------+
```

#### Políticas de Tráfego entre VLANs:
1. **VLAN 20 (CFTV) $\rightarrow$ WAN:** **BLOQUEADO**. Nenhuma câmera possui rota para a internet, impedindo que firmware vulnerável ou botnets (Mirai/Reaper) realizem conexões reversas. O tráfego de vídeo flui unicamente para o IP do container Frigate na VLAN 10.
2. **VLAN 30 (IoT) $\rightarrow$ WAN:** **BLOQUEADO**. Dispositivos ESP32 e sensores comunicam-se apenas com o broker MQTT (VLAN 10).
3. **VLAN 40 (VoIP) $\rightarrow$ WAN:** Liberado exclusivamente para o IP da operadora VoIP SIP (tronco SIP) para realização de chamadas externas. QoS configurado com marcação DSCP 46 (Expedited Forwarding) garantindo baixa latência e jitter nulo para a voz.
4. **VLAN 99 (VPN WireGuard) $\rightarrow$ Todas as VLANs:** Permitido apenas com autenticação por chave assimétrica Curve25519, possibilitando acesso completo do morador de qualquer lugar do mundo.

---

## 4. Integração das Tecnologias Estudadas na Disciplina

```mermaid
flowchart TD
    subgraph Dispositivos_Campo["Camada de Perímetro e Sensoriamento"]
        IVA["Sensores Barreira IVA (Muro)"] -->|Contato Seco| ESP32["ESP32 Ethernet IoT"]
        PIR["Sensores PIR Externos"] -->|Zigbee 3.0| ZB_Dongle["Coordenador Zigbee"]
        CAM["Câmeras IP 4MP + PTZ"] -->|RTSP H.265| Frigate["Frigate NVR (Coral TPU)"]
    end

    subgraph Hub_Convergente["Servidor Central (Docker Containers)"]
        ESP32 -->|MQTT / MQTT-SN| Mosquitto["Eclipse Mosquitto (Broker)"]
        ZB_Dongle -->|Zigbee2MQTT| Mosquitto
        Frigate -->|Detecção Humano MQTT| Mosquitto
        
        Mosquitto <-->|Eventos de Alarme| HA["Home Assistant Core"]
        
        HA -->|SQL INSERT| MySQL[("Banco MySQL 8.0")]
        HA -->|AMI / AGI Trigger| Asterisk["Asterisk PBX 20"]
        HA -->|Payload de Texto| Piper["Piper TTS (Síntese de Voz)"]
        Piper -->|Áudio WAV/PCM| Asterisk
    end

    subgraph Acoes_Dissuasao_Notificacao["Camada de Atuação e Convergência"]
        Asterisk -->|SIP / RTP| Horn["Corneta IP Fanvil (Voz Dissuasiva 110dB)"]
        Asterisk -->|Tronco SIP / GSM| TelProp["Telefone Celular do Proprietário (URA Interativa)"]
        HA -->|MQTT Command| Refletor["Refletores LED Estroboscópio"]
        HA -->|Push Seguro / WebRTC| WireGuard["WireGuard VPN (App Mobile)"]
    end
```

### 4.1 IoT, MQTT e MQTT-SN
- **Broker Central:** Eclipse Mosquitto operando na porta 1883 (interna) e 8883 (TLS com autenticação por certificado e usuário/senha).
- **Estrutura de Tópicos:**
  - Telemetria de sensores: `residencia/seguranca/sensores/<local>/estado` (ex: `fundo_esquerda`, `perimetro_muro_1`).
  - Eventos de visão computacional: `frigate/events` (JSON contendo `label: person`, `confidence: 0.94`, `snapshot_url`).
  - Atuadores: `residencia/seguranca/dissuasao/<dispositivo>/set` (`sirene`, `holofote`, `audio`).
- **Suporte a MQTT-SN (Sensor Networks):**
  - Implementado através do gateway Eclipse Paho MQTT-SN Gateway rodando em container Docker.
  - Sensores operando com microcontroladores ultrabaixo consumo comunicam-se via UDP com identificadores de tópico numéricos de 2 bytes (Topic ID), economizando largura de banda e bateria.

### 4.2 SIP, Asterisk, URA e TTS
Quando uma invasão é confirmada, o Home Assistant dispara via **Asterisk Manager Interface (AMI)** um script de chamada de urgência:

1. **Geração de Áudio Dinâmico via TTS (Piper TTS):**
   - O sistema gera arquivos de áudio sob demanda com a data, hora e local exato:
   - *Texto de Dissuasão (Emitido na Corneta Externa):* `"Atenção! Você violou o perímetro dos fundos da residência. Suas imagens estão sendo transmitidas para as autoridades policiais. Afaste-se imediatamente!"`
   - *Texto da URA (Transmitido ao Telefone do Dono):* `"Alerta de invasão detectada na lateral esquerda às 22 horas e 14 minutos. Pressione 1 para ouvir o ambiente, 2 para acionar sirene de 110 decibéis, 3 para falar na corneta, ou 4 para desarmar."`

2. **Dialplan do Asterisk (`extensions.conf`):**
```ini
[general]
static=yes
writeprotect=no

[alarme-urgencia]
exten => s,1,NoOp(--- INICIO DE ALERTA DE INVASAO RESIDENCIAL ---)
 same => n,Answer()
 same => n,Wait(1)
 same => n,Playback(/var/lib/asterisk/sounds/tts/alerta_invasao_temp)
 same => n(menu),Background(/var/lib/asterisk/sounds/tts/menu_ura)
 same => n,WaitExten(5)

exten => 1,1,NoOp(Proprietario selecionou ouvir ambiente)
 same => n,ChanSpy(PJSIP/corneta-fanvil,q)
 same => n,Goto(s,menu)

exten => 2,1,NoOp(Proprietario disparou sirene maxima)
 same => n,System(/usr/local/bin/acionar_sirene.sh 100)
 same => n,Playback(/var/lib/asterisk/sounds/tts/sirene_acionada)
 same => n,Goto(s,menu)

exten => 3,1,NoOp(Proprietario selecionou viva-voz na corneta)
 same => n,Dial(PJSIP/corneta-fanvil,20)
 same => n,Goto(s,menu)

exten => 4,1,NoOp(Desarme autenticado do alarme)
 same => n,System(/usr/local/bin/desarmar_alarme.sh)
 same => n,Playback(/var/lib/asterisk/sounds/tts/alarme_desarmado)
 same => n,Hangup()

exten => t,1,NoOp(Timeout de resposta da URA - Manter alarme alto)
 same => n,Playback(/var/lib/asterisk/sounds/tts/repetindo)
 same => n,Goto(s,menu)
```

### 4.3 Modelagem do Banco de Dados MySQL
O registro de auditoria e conformidade de todos os eventos é persistido no MySQL 8.0 através de tabelas relacionais com chaves estrangeiras e índices temporais otimizados:

```sql
-- DDL para o Banco de Dados de Segurança Residencial Convergente
CREATE DATABASE IF NOT EXISTS seguranca_residencial CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE seguranca_residencial;

-- 1. Tabela de Zonas e Dispositivos
CREATE TABLE dispositivos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(80) NOT NULL,
    tipo ENUM('CAMERA_IA', 'SENSOR_IVA', 'SENSOR_PIR', 'CORNETA_SIP', 'HOLOFOTE') NOT NULL,
    zona ENUM('FRENTE', 'FUNDOS_CENTRO', 'FUNDOS_ESQUERDA', 'CORREDOR_LAT_DIR', 'CORREDOR_LAT_ESQ', 'INTERNO') NOT NULL,
    ip_rede VARCHAR(45) NULL,
    mac_address VARCHAR(17) NULL,
    status ENUM('ONLINE', 'OFFLINE', 'EM_FALHA') DEFAULT 'ONLINE',
    ultima_comunicacao DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 2. Tabela de Ocorrências e Eventos
CREATE TABLE ocorrencias (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    data_hora TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    dispositivo_id INT NOT NULL,
    tipo_evento ENUM('MOVIMENTO_SUSPEITO', 'VIOLACAO_PERIMETRO', 'FALHA_ENERGIA', 'FALHA_INTERNET', 'TAMPER') NOT NULL,
    nivel_severidade TINYINT NOT NULL COMMENT '1: Baixo, 2: Médio, 3: Crítico/Invasão',
    caminho_snapshot VARCHAR(255) NULL,
    caminho_video VARCHAR(255) NULL,
    tamanho_evidencia_kb INT UNSIGNED DEFAULT 0,
    descricao TEXT NULL,
    INDEX idx_data_hora (data_hora),
    INDEX idx_severidade (nivel_severidade),
    CONSTRAINT fk_dispositivo FOREIGN KEY (dispositivo_id) REFERENCES dispositivos(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- 3. Tabela de Ações Executadas e Comunicação
CREATE TABLE acoes_tomadas (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    ocorrencia_id BIGINT NOT NULL,
    tipo_acao ENUM('DISSUASAO_VOZ_TTS', 'ESTROBO_LED', 'CHAMADA_SIP_URA', 'PUSH_NOTIFICATION', 'SMS_CONTINGENCIA') NOT NULL,
    data_hora_execucao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status_execucao ENUM('SUCESSO', 'FALHA', 'SEM_RESPOSTA') DEFAULT 'SUCESSO',
    detalhes_acao VARCHAR(255) NULL,
    CONSTRAINT fk_ocorrencia FOREIGN KEY (ocorrencia_id) REFERENCES ocorrencias(id) ON DELETE CASCADE
) ENGINE=InnoDB;
```

### 4.4 Orquestração em Containers (Docker Compose)
Toda a infraestrutura de software roda isolada e orquestrada via Docker Compose no servidor Mini PC, com volumes persistentes e reinicialização automática (`restart: unless-stopped`):

```yaml
version: '3.8'

services:
  # Orquestrador Central
  homeassistant:
    container_name: homeassistant
    image: ghcr.io/home-assistant/home-assistant:stable
    restart: unless-stopped
    privileged: true
    network_mode: host
    environment:
      - TZ=America/Sao_Paulo
    volumes:
      - /opt/homeassistant/config:/config
      - /run/dbus:/run/dbus:ro
      - /dev/serial/by-id:/dev/serial/by-id

  # Broker MQTT
  mosquitto:
    container_name: mosquitto
    image: eclipse-mosquitto:2.0
    restart: unless-stopped
    ports:
      - "1883:1883"
      - "8883:8883"
    volumes:
      - /opt/mosquitto/config:/mosquitto/config
      - /opt/mosquitto/data:/mosquitto/data
      - /opt/mosquitto/log:/mosquitto/log

  # NVR com IA Edge e Suporte ao Coral TPU
  frigate:
    container_name: frigate
    image: ghcr.io/blakeblackshear/frigate:stable
    restart: unless-stopped
    shm_size: "128mb"
    privileged: true
    devices:
      - /dev/bus/usb:/dev/bus/usb # Conexão do Google Coral USB
      - /dev/dri/renderD128:/dev/dri/renderD128 # Aceleração Gráfica Intel QuickSync
    volumes:
      - /opt/frigate/config.yml:/config/config.yml
      - /mnt/storage_cftv/frigate:/media/frigate
      - type: tmpfs
        target: /tmp/cache
        tmpfs:
          size: 1000000000
    ports:
      - "5000:5000"
      - "8554:8554" # RTSP Restream

  # Central Telefônica IP PBX
  asterisk:
    container_name: asterisk
    image: andrius/asterisk:20-cert
    restart: unless-stopped
    network_mode: host
    volumes:
      - /opt/asterisk/etc/asterisk:/etc/asterisk
      - /opt/asterisk/var/spool/asterisk:/var/spool/asterisk
      - /opt/asterisk/var/log/asterisk:/var/log/asterisk
      - /opt/piper/sounds:/var/lib/asterisk/sounds/tts

  # Banco de Dados de Auditoria e Eventos
  mysql:
    container_name: mysql_seguranca
    image: mysql:8.0
    restart: unless-stopped
    environment:
      MYSQL_ROOT_PASSWORD: SenhaSeguraRootDb123!
      MYSQL_DATABASE: seguranca_residencial
      MYSQL_USER: seg_user
      MYSQL_PASSWORD: SenhaUserDb123!
    ports:
      - "3306:3306"
    volumes:
      - /opt/mysql/data:/var/lib/mysql
      - /opt/mysql/init:/docker-entrypoint-initdb.d

  # Servidor VPN WireGuard
  wireguard:
    container_name: wireguard
    image: lscr.io/linuxserver/wireguard:latest
    restart: unless-stopped
    cap_add:
      - NET_ADMIN
      - SYS_MODULE
    environment:
      - PUID=1000
      - PGID=1000
      - TZ=America/Sao_Paulo
      - SERVERURL=meualarme.ddns.net
      - SERVERPORT=51820
      - PEERS=proprietario_smartphone,proprietario_notebook
      - INTERNAL_SUBNET=10.10.99.0
    ports:
      - "51820:51820/udp"
    volumes:
      - /opt/wireguard/config:/config
      - /lib/modules:/lib/modules
    sysctls:
      - net.ipv4.conf.all.src_valid_mark=1
```

---

## 5. Dimensionamento Volumétrico de Armazenamento de Dados

A arquitetura adota a estratégia de **Dual-Streaming (Stream Duplo)** para otimização de largura de banda e capacidade de retenção:
- **Sub-stream (Gravação Contínua 24/7):** Resolução 720p HD ($1280 \times 720$), codec H.265+, 10 fps, bitrate constante de $384\text{ kbps}$ por canal.
- **Main-stream (Gravação por Detecção de Evento IA):** Resolução 4MP ($2560 \times 1440$), codec H.265+, 20 fps, bitrate de $2.048\text{ kbps}$ (ativada unicamente quando há detecção de pessoas ou violação).

### 5.1 Fórmulas Matemáticas de Armazenamento
O volume de dados diário gerado ($V_{\text{dia}}$) em Megabytes é calculado pela relação:
$$V_{\text{dia}} = \frac{\text{Bitrate (kbps)} \times \text{Tempo (segundos)}}{8 \times 1.024}$$

Onde $86.400\text{ segundos} = 24\text{ horas}$.

#### A. Gravação Contínua em Baixa Resolução (4 câmeras):
$$V_{\text{sub-stream}} = \frac{384 \times 86.400}{8.192} \approx 4.050\text{ MB/dia por câmera} \approx 3,95\text{ GB/dia por câmera}$$
Para as 4 câmeras:
$$V_{\text{sub-total}} = 4 \times 3,95\text{ GB} = \mathbf{15,8\text{ GB/dia}}$$

#### B. Gravação em Alta Resolução por Eventos (Estimativa de 45 minutos de eventos por dia por câmera):
Tempo ativo: $45\text{ min} = 2.700\text{ segundos}$.
$$V_{\text{main-stream}} = \frac{2.048 \times 2.700}{8.192} \approx 675\text{ MB/dia por câmera}$$
Para as 4 câmeras:
$$V_{\text{main-total}} = 4 \times 0,66\text{ GB} = \mathbf{2,64\text{ GB/dia}}$$

#### C. Armazenamento de Snapshots e Banco de Dados MySQL:
- Cada evento armazena 5 fotos de alta definição ($2560 \times 1440$ em JPEG com compressão média de $350\text{ KB}$ cada) = $1,75\text{ MB}$ por evento.
- Média de 30 eventos diários = $52,5\text{ MB/dia}$.
- Registros textuais no MySQL (tabelas `ocorrencias` e `acoes_tomadas`): aproximadamente $1\text{ MB/dia}$.

#### D. Consolidação Geral Diária e Mensal:
$$\text{Consumo Diário Total} = 15,8\text{ GB} + 2,64\text{ GB} + 0,05\text{ GB} + 0,001\text{ GB} = \mathbf{18,5\text{ GB/dia}}$$
$$\text{Consumo Mensal (30 dias)} = 18,5\text{ GB} \times 30 = \mathbf{555\text{ GB/mês}}$$

> **Conclusão de Dimensionamento:** O disco rígido **WD Purple de 4TB (3.725 GB utilizáveis)** comporta com folga mais de **200 dias contínuos** de histórico completo antes de requerer sobrescrita FIFO cíclica, garantindo margem de retenção amplamente superior ao requisito pericial padrão de 30 a 60 dias.

---

## 6. Estratégias de Dissuasão Escalonada e Prevenção

Para mitigar a invasão de forma proativa sem colocar vidas humanas em risco imediato, o sistema atua em **três fases de escalonamento progressivo**:

```mermaid
stateDiagram-v2
    [*] --> Monitoramento_Passivo
    
    Monitoramento_Passivo --> Alerta_Amarelo: Detecção em Zona Perimetral Externa (>3s)
    Alerta_Amarelo --> Monitoramento_Passivo: Alvo afasta-se da residência
    
    Alerta_Amarelo --> Invasao_Confirmada: Violação de Barreira IVA ou Transposição de Muro
    Invasao_Confirmada --> Dissuasao_Ativa: Disparo de Ações em Campo
    
    state Dissuasao_Ativa {
        [*] --> Holofote_Estrobo: Refletores 50W em Modo Estroboscópico
        Holofote_Estrobo --> TTS_Externo: Corneta SIP 110dB (Mensagem Intimidatória)
        TTS_Externo --> Ligacao_Asterisk: Discagem para Celular do Morador via URA
    }
    
    Dissuasao_Ativa --> Persistencia_Invasor: Invasor não evadiu em 30 segundos
    Persistencia_Invasor --> Sirene_Continua: Sirene Bitonal + Envio de Evidências Cloud + Botão de Emergência 190
```

1. **Nível 1 - Atenção (Zona de Aproximação Perimetral):**
   - Se uma pessoa permanecer por mais de 3 segundos encostada no muro externo frontal ou nos fundos, a câmera PTZ focaliza o alvo com auto-tracking.
   - Os refletores LED iluminam a área em luz branca morna (cortesia/dissuasão sutil), sinalizando visualmente que o espaço é vigiado.
2. **Nível 2 - Intrusão e Violação Perimetral (Muros/Corredores):**
   - Transposição de feixe IVA ou identificação de invasor transpondo o muro.
   - Refletores comutam instantaneamente para **flash estroboscópico de alta intensidade**, desorientando a visão do intruso.
   - A corneta SIP emite mensagem sintetizada com voz autoritária: *"Atenção: Você está em propriedade privada monitorada. Imagens enviadas em tempo real para a polícia."*
   - O Asterisk inicia ligação imediata via tronco SIP para o proprietário com a URA interativa.
3. **Nível 3 - Persistência do Invasor:**
   - Se o intruso avançar em direção às portas ou janelas, sirene contínua de 110 dB é ativada.
   - O sistema envia pacote compactado de snapshots criptografados via WireGuard para servidor de backup em nuvem remota para assegurar a cadeia de custódia das evidências caso o equipamento local seja destruído.

---

## 7. Tolerância a Falhas e Continuidade Operacional

Para atender estritamente ao **Requisito 8 (Continuar funcionando mesmo diante de falhas de internet ou energia)**:

### 7.1 Resiliência Elétrica
1. **Nobreak Senoidal Online de 1.500 VA + Bateria Estacionária Externa 45 Ah:**
   - Carga crítica estimada:
     - Mini PC Servidor: $25\text{ W}$
     - Switch PoE + Câmeras (4 unidades): $35\text{ W}$
     - Roteador Mikrotik + Modem 4G: $12\text{ W}$
     - Módulos IoT e Sensores: $8\text{ W}$
     - **Consumo Total Contínuo:** $\approx 80\text{ W}$.
   - **Autonomia Projetada:** A bateria de $45\text{ Ah}$ em $12\text{ V}$ armazena $540\text{ Wh}$. Considerando eficiência do inversor de $80\%$, a autonomia em caso de corte intencional ou acidental da rede elétrica é de aproximadamente:
     $$\text{Autonomia} = \frac{540\text{ Wh} \times 0,80}{80\text{ W}} \approx \mathbf{5,4\text{ horas contínuas}}$$
   - O Nobreak comunica seu estado via USB ao Home Assistant através do protocolo **Network UPS Tools (NUT)**. Em caso de queda de energia, o sistema entra em modo de conservação, desativando iluminação não essencial e priorizando apenas segurança.

### 7.2 Resiliência de Conectividade (Dual-WAN Failover)
1. **Link Primário:** Fibra Óptica GPON residencial ligada na porta `ether1` do Mikrotik hEX S.
2. **Link Secundário (Failover):** Modem USB 4G LTE conectado à porta USB do roteador, com cartão SIM M2M multirrede.
3. **Mecanismo de Checagem (Watchdog / Netwatch):**
   - O roteador envia pacotes ICMP periódicos (a cada 5 segundos) para servidores DNS públicos (`1.1.1.1` e `8.8.8.8`) via tabela de roteamento estrita na WAN 1.
   - Se houver perda consecutiva de 3 pings (corte de cabo físico da fibra), a tabela de rotas comuta em menos de **1,5 segundo** para a interface 4G (`lte1`).
   - Se ambas as conexões IP caírem (bloqueador de sinal/jammer), o módulo local aciona um modem GSM serial independente via comandos AT para envio de **SMS de Pânico** e realização de discagem por canal analógico celular tradicional.

---

## 8. Simulação de Cenário de Invasão (Demonstração Prática)

O diagrama de sequência a seguir detalha a interação precisa entre todos os componentes integrados durante uma simulação de invasão:

```mermaid
sequenceDiagram
    autonumber
    actor Invasor
    participant SensorIVA as Sensores Barreira IVA
    participant CamPTZ as Câmera PTZ / Frigate IA
    participant Broker as Eclipse Mosquitto (MQTT)
    participant HA as Home Assistant Core
    participant TTS as Piper TTS Engine
    participant Asterisk as Asterisk PBX / URA
    participant Corneta as Corneta IP Fanvil (Voz)
    participant Banco as Banco MySQL 8.0
    actor Proprietario as Proprietário (Smartphone)

    Invasor->>SensorIVA: Rompe feixes no muro esquerdo dos fundos
    SensorIVA->>Broker: Publica: residencia/sensores/fundo_esq/violado (QoS 2)
    Broker->>HA: Notifica evento de invasão
    
    par Validação Cruzada Visual
        HA->>CamPTZ: Comanda preset PTZ para "Muro Esquerdo Fundos"
        CamPTZ->>HA: Frame analisado via Coral TPU -> "Pessoa Detectada (97%)"
    end

    HA->>Banco: INSERT ocorrencia (ID, DataHora, 'VIOLACAO_PERIMETRO', 'FUNDOS_ESQUERDA')
    
    par Ação de Dissuasão Imediata em Campo
        HA->>Broker: Publica: residencia/dissuasao/holofote (Modo: Estrobo)
        HA->>TTS: Gera áudio WAV com mensagem intimidatória
        TTS->>Asterisk: Grava alerta_invasao.wav
        Asterisk->>Corneta: Chamada PJSIP Auto-Answer com RTP de Áudio 110dB
        Corneta-->>Invasor: Emite voz autoritária e estrobo na cara do invasor
    end

    par Notificação Remota ao Proprietário
        HA->>Proprietario: Notificação Push com snapshot (WireGuard VPN)
        Asterisk->>Proprietario: Discagem Telefônica para Celular (Tronco VoIP)
        Proprietario->>Asterisk: Atende a chamada telefônica
        Asterisk->>Proprietario: Reproduz URA: "Invasão nos fundos. Digite 1 p/ Corneta, 2 p/ Sirene..."
        Proprietario->>Asterisk: Pressiona '2' (DTMF)
        Asterisk->>HA: Aciona webhook / comando de Sirene Máxima
        HA->>Banco: INSERT acoes_tomadas (Ocorrencia_ID, 'CHAMADA_SIP_URA', 'SUCESSO')
    end
```

---

## 9. Requisitos Avançados e Inovações Tecnológicas Propostas

Além dos componentes essenciais exigidos, o projeto contempla quatro tecnologias avançadas que elevam o grau de confiabilidade e autonomia da solução:

1. **Visão Computacional Local com Acelerador Google Coral TPU:**
   - Elimina dependência de nuvem e reduz a latência de inferência de 250 ms para meros **8 ms por frame**, permitindo interceptar o invasor antes mesmo de seu pé tocar o solo do quintal.
2. **Integração de Drone de Ronda Perimetral Automatizado (SFF - Small Flying Frigate):**
   - Mini drone equipado com transmissão RTSP Wi-Fi 6 em malha, alocado em doca de recarga por indução resistente a intempéries na cobertura da casa.
   - Disparo automático em caso de perda de comunicação dos sensores dos fundos para varredura aérea das árvores 2 e 3, transmitindo vídeo em tempo real para a URA do proprietário.
3. **Sensores de Reconhecimento Acústico com Aprendizado de Máquina (Edge ML):**
   - Microfones direcionais acoplados a microcontroladores ESP32 rodando modelos TinyML treinados para identificar assinaturas espectrais de **estilhaçamento de vidro temperado**, **impacto de alavancas em portas** e **disparos de armas**, diferenciando-os de trovões ou frutos caindo.
4. **Armazenamento Criptografado Offsite com Imutabilidade (WORM / Object Lock):**
   - A cada ocorrência gravada, as evidências são assinadas digitalmente com chave privada RSA 4096-bit e transmitidas via túnel WireGuard para um bucket de armazenamento S3 com política *Object Lock*, impossibilitando que mesmo um invasor experiente que roube o servidor físico possa apagar os rastros periciais.

---

## 10. Conclusão e Viabilidade Técnica do Projeto

O projeto cumpre com excelência todos os requisitos do desafio acadêmico e profissional de **Redes Convergentes**:
- Demonstra a união simbiótica entre **telefonia IP (Asterisk/SIP)**, **telemetria em tempo real (MQTT/MQTT-SN)**, **computação em borda e containers (Docker/Linux)**, **banco de dados de auditoria (MySQL)** e **segurança criptográfica (WireGuard/VLANs)**.
- O problema específico de falsos positivos das três árvores é totalmente neutralizado através da filtragem contextual de IA Edge somada ao duplo feixe sincronizado.
- O sistema é auto-suficiente energeticamente por mais de 5 horas e mantém comunicação operacional contínua mesmo com corte físico das linhas de transmissão, assegurando a inviolabilidade patrimonial e a preservação total das evidências.
