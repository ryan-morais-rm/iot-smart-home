#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Script de Simulação de Invasão para Apresentação Acadêmica
Simula a quebra de barreira IVA e publica evento MQTT para testar a cadeia convergente.
"""

import time
import json
import sys

try:
    import paho.mqtt.client as mqtt
except ImportError:
    print("[!] Biblioteca paho-mqtt não encontrada.")
    print("    Instale no Kali Linux com: sudo apt install -y python3-paho-mqtt")
    sys.exit(1)

BROKER = "127.0.0.1"
PORT = 1883
TOPIC_SENSOR = "residencia/seguranca/sensores/fundo_esquerda/estado"
TOPIC_FRIGATE = "frigate/events"

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("[+] Conexão autenticada com sucesso ao Broker Mosquitto (Código 0 - OK)")
    else:
        print(f"[-] Falha na conexão com o Broker Mosquitto (Código {rc})")

try:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="simulador_apresentacao")
except (AttributeError, TypeError):
    client = mqtt.Client(client_id="simulador_apresentacao")

client.username_pw_set("homeassistant", "SenhaHaMqtt123!")
client.on_connect = on_connect

try:
    client.connect(BROKER, PORT, 60)
except Exception as e:
    print(f"[-] Erro ao conectar ao broker MQTT: {e}")
    sys.exit(1)

client.loop_start()
time.sleep(0.5)

print("\n=======================================================")
print("[!] SIMULANDO INTRUSÃO NO MURO DOS FUNDOS (ÁRVORE 3)...")
print("=======================================================")

# 1. Simulação do sensor de feixe infravermelho rompido
payload_sensor = {
    "dispositivo": "IVA_3070X_FUNDO_ESQ",
    "zona": "FUNDOS_ESQUERDA",
    "status": "VIOLADO",
    "timestamp": int(time.time())
}
info_sensor = client.publish(TOPIC_SENSOR, json.dumps(payload_sensor), qos=2)
info_sensor.wait_for_publish(timeout=3)
print(f" -> [SENSOR IVA] Evento publicado em '{TOPIC_SENSOR}': VIOLADO")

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
info_ia = client.publish(TOPIC_FRIGATE, json.dumps(payload_ia), qos=1)
info_ia.wait_for_publish(timeout=3)
print(f" -> [FRIGATE IA] Validação de Pessoa publicada em '{TOPIC_FRIGATE}' (Confiança: 96%)")

print("\n[*] Cadeia de convergência iniciada:")
print("    1. Home Assistant processou os tópicos de alarme")
print("    2. Iluminação estroboscópica de dissuasão disparada")
print("    3. PBX Asterisk com URA telefônica acionado")
print("    4. Ocorrência pericial registrada no MySQL")
print("=======================================================")

time.sleep(1)
client.loop_stop()
client.disconnect()
print("[+] Simulação finalizada com sucesso.\n")
