#ifndef CONFIG_H
#define CONFIG_H

#define MQTT_SERVER      "192.168.10.5"
#define MQTT_PORT        1883
#define MQTT_USER        "esp32_sensores"
#define MQTT_PASS        "SenhaEsp32Mqtt123!"

#define PIN_FEIXE_IVA_1  4   // Pino de entrada digital da barreira óptica
#define PIN_TAMPER_CASE  5   // Pino anti-violação (tamper switch)

#define TOPIC_ESTADO     "residencia/seguranca/sensores/fundo_esquerda/estado"
#define TOPIC_TELEMETRIA "residencia/seguranca/sensores/fundo_esquerda/telemetria"

#endif
