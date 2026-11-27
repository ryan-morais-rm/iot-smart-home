#include <Arduino.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include "config.h"

WiFiClient espClient;
PubSubClient client(espClient);

int estadoAnterior = HIGH;

void reconectarMQTT() {
  while (!client.connected()) {
    if (client.connect("ESP32_Barreira_Fundos", MQTT_USER, MQTT_PASS)) {
      client.publish(TOPIC_TELEMETRIA, "{"status": "ONLINE"}", true);
    } else {
      delay(2000);
    }
  }
}

void setup() {
  pinMode(PIN_FEIXE_IVA_1, INPUT_PULLUP);
  pinMode(PIN_TAMPER_CASE, INPUT_PULLUP);
  Serial.begin(115200);

  client.setServer(MQTT_SERVER, MQTT_PORT);
}

void loop() {
  if (!client.connected()) {
    reconectarMQTT();
  }
  client.loop();

  int leituraAtual = digitalRead(PIN_FEIXE_IVA_1);

  if (leituraAtual != estadoAnterior) {
    estadoAnterior = leituraAtual;

    StaticJsonDocument<200> doc;
    doc["dispositivo"] = "IVA_3070X_FUNDO_ESQ";
    doc["zona"] = "FUNDOS_ESQUERDA";
    doc["status"] = (leituraAtual == LOW) ? "VIOLADO" : "NORMAL";
    doc["uptime_ms"] = millis();

    char buffer[256];
    serializeJson(doc, buffer);

    client.publish(TOPIC_ESTADO, buffer, true);
    Serial.printf("[SENSOR] Estado alterado: %s\n", buffer);
  }

  delay(50);
}
