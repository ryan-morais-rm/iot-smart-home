#!/bin/bash
# ==============================================================================
# Script de Verificação de Saúde dos Componentes de Redes Convergentes
# ==============================================================================

echo "=== INICIANDO HEALTHCHECK DO SISTEMA INTELIGENTE ==="
echo ""

# 1. Verifica Containers Docker
echo -n "[*] Verificando Containers Docker... "
CONTAINERS=("homeassistant" "mosquitto" "frigate" "asterisk" "mysql_seguranca" "wireguard")
ALL_OK=true
for c in "${CONTAINERS[@]}"; do
    STATUS=$(docker inspect -f '{{.State.Running}}' "$c" 2>/dev/null)
    if [ "$STATUS" != "true" ]; then
        echo -e "\n[ALERTA] Container $c está PARADO ou INEXISTENTE (execute: docker compose up -d)"
        ALL_OK=false
    fi
done
if [ "$ALL_OK" = true ]; then
    echo "TODOS ONLINE [OK]"
fi

# 2. Testa Conectividade com o Broker MQTT
echo -n "[*] Testando Broker Mosquitto (Porta 1883)... "
nc -z -w2 127.0.0.1 1883 > /dev/null 2>&1 && echo "PORTA ABERTA [OK]" || echo "[OFFLINE]"

# 3. Testa Asterisk PBX
echo -n "[*] Testando Asterisk PBX... "
docker exec asterisk asterisk -rx "core show version" > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "OPERACIONAL [OK]"
else
    echo "[OFFLINE / AGUARDANDO SUBIDA]"
fi

# 4. Testa Banco de Dados MySQL
echo -n "[*] Testando Consulta ao Banco MySQL... "
docker exec mysql_seguranca mysqladmin ping -u seg_user -pSenhaUserDb123! --silent > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "RESPONDEU [OK]"
else
    echo "[OFFLINE / INICIALIZANDO]"
fi

echo ""
echo "=== VERIFICAÇÃO CONCLUÍDA ==="
