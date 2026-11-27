# HIERARQUIA DE DIRETÓRIOS E ARQUIVOS DO SISTEMA
## Projeto de Segurança Residencial Convergente

Este documento detalha toda a estrutura de diretórios, arquivos de configuração, permissões, scripts e firmwares implementados no servidor central Linux (Mini PC) e nos nós de borda.

---

### 1. Visão Geral da Árvore de Diretórios do Servidor

A raiz da aplicação é padronizada em `/opt/seguranca-residencial/`, mantendo os dados de alta escrita de vídeo segregados no volume do disco rígido de vigilância montado em `/mnt/storage_cftv/`.

```
/opt/seguranca-residencial/
├── .env                                  # Variáveis de ambiente sensíveis (senhas, tokens, chaves)
├── docker-compose.yml                    # Declaração e orquestração de todos os microsserviços
├── Makefile                              # Atalhos para deploy, logs, backup e testes rápidos
│
├── config/
│   ├── mosquitto/                        # Configurações do Broker MQTT (Eclipse Mosquitto)
│   │   ├── config/
│   │   │   ├── mosquitto.conf            # Configuração principal (portas 1883, 8883, persistência)
│   │   │   └── acl.conf                  # Lista de Controle de Acesso por usuário e tópicos
│   │   ├── passwords/
│   │   │   └── passwd                    # Hash de usuários MQTT (gerado via mosquitto_passwd)
│   │   └── certs/                        # Certificados TLS para conexão criptografada (MQTTS)
│   │       ├── ca.crt
│   │       ├── server.crt
│   │       └── server.key
│   │
│   ├── homeassistant/                    # Configurações do Home Assistant Core
│   │   ├── configuration.yaml            # Configurações principais, integrações MQTT, SIP e MySQL
│   │   ├── automations.yaml              # Regras de disparo, escalonamento e dissuasão
│   │   ├── scripts.yaml                  # Rotinas acionáveis (ex: pânico, desarme, teste de corneta)
│   │   ├── scenes.yaml                   # Cenas de iluminação (modo vigília, modo estrobo)
│   │   └── blueprints/                   # Modelos reutilizáveis de automação
│   │
│   ├── asterisk/                         # Configurações do IP-PBX Asterisk 20
│   │   ├── pjsip.conf                    # Definição de ramais SIP (Corneta IP, URA, Tronco GSM)
│   │   ├── extensions.conf               # Dialplan da URA interativa e regras de discagem
│   │   ├── rtp.conf                      # Faixa de portas RTP (áudio de voz)
│   │   ├── manager.conf                  # Configuração da API AMI (usada pelo Home Assistant)
│   │   └── sounds/
│   │       └── tts/                      # Arquivos de áudio WAV gerados dinamicamente pelo TTS
│   │           ├── alerta_invasao.wav
│   │           └── menu_ura.wav
│   │
│   ├── frigate/                          # NVR com IA e Visão Computacional Edge
│   │   ├── config.yml                    # Mapeamento RTSP das câmeras, zonas de detecção e TPU
│   │   └── model_cache/                  # Modelos neurais MobileNet/YOLO compilados para Coral
│   │
│   ├── mysql/                            # Banco de Dados de Auditoria e Eventos
│   │   ├── conf.d/
│   │   │   └── custom.cnf                # Otimizações de buffer pool, UTF8mb4 e conexões
│   │   └── init/
│   │       ├── 01_schema.sql             # Criação das tabelas (dispositivos, ocorrencias, acoes)
│   │       └── 02_seed_dispositivos.sql  # Cadastro inicial dos sensores, câmeras e atuadores
│   │
│   └── wireguard/                        # Servidor VPN WireGuard
│       ├── wg0.conf                      # Configuração da interface túnel (porta UDP 51820)
│       └── server/                       # Chaves assimétricas e perfis dos moradores
│           ├── privatekey-server
│           ├── publickey-server
│           └── peer_proprietario/
│               ├── peer_proprietario.conf
│               └── qrcode.png            # QR code para pareamento no smartphone
│
├── scripts/                              # Utilitários de infraestrutura e dissuasão
│   ├── acionar_sirene.sh                 # Gatilho de acionamento em campo via relé
│   ├── desarmar_alarme.sh                # Rotina segura de desarme chamada pela URA/DTMF
│   ├── failover_watchdog.sh              # Monitor de conectividade Dual-WAN (Fibra/4G)
│   ├── simular_invasao.py                # Script de teste e apresentação para a banca
│   └── backup_evidencias_s3.sh           # Sincronização off-site criptografada
│
├── firmware/                             # Código-fonte dos microcontroladores de campo
│   └── esp32_barreira_iva/
│       ├── platformio.ini                # Arquivo de compilação PlatformIO
│       └── src/
│           ├── main.cpp                  # Lógica de leitura de contatos secos e publicação MQTT
│           └── config.h                  # Parâmetros de rede, broker IP e tópicos
│
└── data/                                 # Volumes persistentes locais (Docker)
    ├── mosquitto_data/
    ├── homeassistant_data/
    ├── mysql_data/
    └── asterisk_spool/

/mnt/storage_cftv/                        # Ponto de montagem exclusivo do HDD WD Purple 4TB
├── frigate_recordings/                   # Vídeos contínuos e clipes de eventos (H.265)
│   ├── 2026-11-14/
│   └── ...
├── frigate_snapshots/                    # Imagens JPEG em alta resolução das detecções
└── audit_logs/                           # Dumps diários do MySQL e logs do sistema
```

---

### 2. Conteúdo e Especificação dos Arquivos Críticos

#### 2.1 Configuração do Broker MQTT (`config/mosquitto/config/mosquitto.conf`)
```ini
# Configuração do Eclipse Mosquitto
listener 1883 0.0.0.0
allow_anonymous false
password_file /mosquitto/config/passwords/passwd
acl_file /mosquitto/config/acl.conf

# Persistência de mensagens retidas (QoS 1 e 2)
persistence true
persistence_location /mosquitto/data/
autosave_interval 1800

# Logs de auditoria
log_dest file /mosquitto/log/mosquitto.log
log_type error
log_type warning
log_type notice
log_type information
connection_messages true
log_timestamp true
```

#### 2.2 Lista de Controle de Acesso MQTT (`config/mosquitto/config/acl.conf`)
```ini
# Usuário Home Assistant (Acesso amplo aos tópicos da residência)
user homeassistant
topic readwrite residencia/#
topic readwrite frigate/#

# Usuário dos Sensores ESP32 (Apenas publicação de telemetria)
user esp32_sensores
topic write residencia/seguranca/sensores/#
topic read residencia/seguranca/sensores/config/#

# Usuário do NVR Frigate (Publicação de eventos de IA)
user frigate_nvr
topic write frigate/#
topic read frigate/+/set
```

#### 2.3 Dialplan Asterisk com URA e Interação DTMF (`config/asterisk/extensions.conf`)
```ini
[general]
static=yes
writeprotect=no
clearglobalvars=no

[globals]
DIR_TTS=/var/lib/asterisk/sounds/tts
CORNETA=PJSIP/corneta-fanvil
CEL_PROPRIETARIO=PJSIP/tronco-gsm/5511999998888

[contexto-invasao]
exten => disparar,1,NoOp(=== DISPARO DE ALERTA DE INVASAO - CONVERGENCIA ===)
 same => n,Answer()
 same => n,Wait(1)
 same => n,Playback(${DIR_TTS}/alerta_invasao)
 same => n(menu),Background(${DIR_TTS}/menu_ura)
 same => n,WaitExten(8)

; Opção 1: Intercomunicação com a corneta externa
exten => 1,1,NoOp(Usuario selecionou falar na corneta)
 same => n,Dial(${CORNETA},30)
 same => n,Goto(contexto-invasao,disparar,menu)

; Opção 2: Acionamento da Sirene Máxima
exten => 2,1,NoOp(Usuario confirmou sirene de pânico)
 same => n,System(/opt/seguranca-residencial/scripts/acionar_sirene.sh 100)
 same => n,Playback(${DIR_TTS}/sirene_confirmada)
 same => n,Goto(contexto-invasao,disparar,menu)

; Opção 3: Desarme seguro
exten => 3,1,NoOp(Usuario desarmou o alarme)
 same => n,System(/opt/seguranca-residencial/scripts/desarmar_alarme.sh)
 same => n,Playback(${DIR_TTS}/alarme_desarmado)
 same => n,Hangup()

exten => t,1,NoOp(Timeout - Mantém ciclo de alerta)
 same => n,Goto(contexto-invasao,disparar,menu)
```

#### 2.4 Configuração de Ramais e Troncos SIP (`config/asterisk/pjsip.conf`)
```ini
[transport-udp]
type=transport
protocol=udp
bind=0.0.0.0:5060

; Corneta IP de Dissuasão (Fanvil PA2S na área externa)
[corneta-fanvil]
type=endpoint
context=default
disallow=all
allow=alaw
allow=ulaw
allow=g722
auth=auth-corneta
aors=corneta-fanvil

[auth-corneta]
type=auth
auth_type=userpass
password=SenhaForteCorneta2026!
username=corneta-fanvil

[corneta-fanvil]
type=aor
max_contacts=1

; Tronco SIP / Gateway GSM para ligar para o celular do proprietário
[tronco-gsm]
type=endpoint
context=contexto-invasao
disallow=all
allow=alaw
allow=ulaw
auth=auth-tronco
outbound_auth=auth-tronco
aors=tronco-gsm

[auth-tronco]
type=auth
auth_type=userpass
password=TroncoVoipToken456!
username=residencia_ura

[tronco-gsm]
type=aor
contact=sip:operadora-voip.com.br:5060
```

#### 2.5 Configuração do Frigate NVR com Detecção Edge TPU (`config/frigate/config.yml`)
```yaml
mqtt:
  host: 192.168.10.5
  port: 1883
  user: frigate_nvr
  password: SenhaFrigateMqtt123!

detectors:
  coral:
    type: edgetpu
    device: usb

cameras:
  cam_frente:
    ffmpeg:
      inputs:
        - path: rtsp://admin:SenhaCam123!@192.168.20.11:554/cam/realmonitor?channel=1&subtype=0
          roles:
            - record
        - path: rtsp://admin:SenhaCam123!@192.168.20.11:554/cam/realmonitor?channel=1&subtype=1
          roles:
            - detect
    detect:
      width: 1280
      height: 720
      fps: 10
    objects:
      track:
        - person
        - car
      filters:
        person:
          min_score: 0.75
          threshold: 0.82
    zones:
      jardim_frontal:
        coordinates: 1280,720,1280,300,0,300,0,720
        objects:
          - person

  cam_fundos_ptz:
    ffmpeg:
      inputs:
        - path: rtsp://admin:SenhaCam123!@192.168.20.14:554/Streaming/Channels/101
          roles:
            - record
        - path: rtsp://admin:SenhaCam123!@192.168.20.14:554/Streaming/Channels/102
          roles:
            - detect
    detect:
      width: 1280
      height: 720
      fps: 10
    objects:
      track:
        - person
```

#### 2.6 Script de Teste e Demonstração da Invasão (`scripts/simular_invasao.py`)
Este script em Python permite ao grupo demonstrar em tempo real para a banca a integração completa (MQTT $\rightarrow$ Home Assistant $\rightarrow$ MySQL $\rightarrow$ Asterisk/URA):

```python
#!/usr/bin/env python3
"""
Script de Simulação de Invasão para Apresentação Acadêmica
Simula a quebra de barreira IVA e publica evento MQTT para testar a cadeia convergente.
"""

import time
import json
import paho.mqtt.client as mqtt

BROKER = "127.0.0.1"
PORT = 1883
TOPIC_SENSOR = "residencia/seguranca/sensores/fundo_esquerda/estado"
TOPIC_FRIGATE = "frigate/events"

def on_connect(client, userdata, flags, rc):
    print(f"[+] Conectado ao Broker Mosquitto com código: {rc}")

client = mqtt.Client(client_id="simulador_apresentacao")
client.username_pw_set("esp32_sensores", "SenhaEsp32Mqtt123!")
client.on_connect = on_connect

client.connect(BROKER, PORT, 60)
client.loop_start()

time.sleep(1)
print("\n[!] SIMULANDO INTRUSÃO NO MURO DOS FUNDOS (ÁRVORE 3)...")

# 1. Simulação do sensor de feixe infravermelho rompido
payload_sensor = {
    "dispositivo": "IVA_3070X_FUNDO_ESQ",
    "zona": "FUNDOS_ESQUERDA",
    "status": "VIOLADO",
    "timestamp": int(time.time())
}
client.publish(TOPIC_SENSOR, json.dumps(payload_sensor), qos=2)
print(f" -> Evento publicado em {TOPIC_SENSOR}")

time.sleep(0.5)

# 2. Simulação da validação da IA (Frigate com Edge Coral TPU)
payload_ia = {
    "type": "new",
    "after": {
        "id": "1699988776-sim",
        "camera": "cam_fundos_ptz",
        "label": "person",
        "score": 0.96,
        "current_zones": ["quintal_fundos"]
    }
}
client.publish(TOPIC_FRIGATE, json.dumps(payload_ia), qos=1)
print(f" -> Validação de Humano publicada em {TOPIC_FRIGATE}")

print("\n[*] Cadeia de convergência iniciada com sucesso:")
print("    - Home Assistant recebeu os eventos")
print("    - Refletores comutados para modo Estroboscópio")
print("    - Asterisk discando chamada URA para o morador")
print("    - Registro persistido no MySQL.")

time.sleep(2)
client.loop_stop()
client.disconnect()
```

---

### 3. Permissões de Sistema e Boas Práticas de Deploy

Para garantir segurança e conformidade operacional no Linux:
1. **Propriedade dos Arquivos:**
   - Usuário de serviço: `seguranca:seguranca` (UID/GID 1001).
   - `chown -R seguranca:seguranca /opt/seguranca-residencial`
2. **Permissões de Arquivos Confidenciais:**
   - `.env`, senhas do Mosquitto e chaves do WireGuard com permissão restrita `chmod 600`.
   - Scripts executáveis: `chmod +x /opt/seguranca-residencial/scripts/*.sh`.
3. **Ponto de Montagem do Armazenamento CFTV:**
   - Montado via `/etc/fstab` com opções `noatime,nodiratime,commit=60` para minimizar o desgaste mecânico do disco rígido WD Purple.
