#!/bin/bash
# Watchdog de comutação automática Dual-WAN (Fibra Óptica -> 4G LTE)
HOST_TESTE="1.1.1.1"
IF_PRIMARIA="eth0"
IF_SECUNDARIA="lte0"

ping -I "$IF_PRIMARIA" -c 3 -W 1 "$HOST_TESTE" > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "[!] WAN 1 (Fibra) INACESSÍVEL! Comutando rota padrão para 4G LTE ($IF_SECUNDARIA)..."
    ip route replace default via 192.168.8.1 dev "$IF_SECUNDARIA"
else
    # Mantém ou restabelece rota primária
    ip route replace default via 192.168.1.1 dev "$IF_PRIMARIA"
fi
