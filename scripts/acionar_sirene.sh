#!/bin/bash
POTENCIA=${1:-100}
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Sirene acionada em ${POTENCIA}% de potencia via comando convergente." >> /opt/seguranca-residencial/data/dissuasao.log
