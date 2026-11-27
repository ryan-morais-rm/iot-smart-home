#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import os
import shutil

call_file = """Channel: PJSIP/tronco-gsm/5511999998888
MaxRetries: 2
RetryTime: 10
WaitTime: 30
Context: contexto-invasao
Extension: disparar
Priority: 1
"""

temp_path = "/tmp/alerta_invasao.call"
target_path = "/var/spool/asterisk/outgoing/alerta_invasao.call"

try:
    with open(temp_path, "w") as f:
        f.write(call_file)
    shutil.move(temp_path, target_path)
    print("[+] Chamada de emergência injetada no spool do Asterisk.")
except Exception as e:
    print(f"[-] Erro ao injetar chamada no Asterisk: {e}")
