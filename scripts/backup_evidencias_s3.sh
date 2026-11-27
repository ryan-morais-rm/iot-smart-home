#!/bin/bash
# Sincronização off-site criptografada de evidências
ORIGEM="/mnt/storage_cftv/frigate_snapshots/"
DESTINO="s3://backup-residencia-seguranca/evidencias/"

echo "[+] Iniciando backup seguro de evidências..."
# rclone sync $ORIGEM $DESTINO --fast-list
