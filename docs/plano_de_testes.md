# PLANO DE TESTES E VALIDAÇÃO DA ARQUITETURA
## Sistema Inteligente de Segurança Residencial - Redes Convergentes

---

### Objetivo deste Documento
Fornecer um roteiro metodológico e prático de testes para comprovar a robustez, a convergência de protocolos e a resiliência do sistema de segurança residencial. Os procedimentos cobrem desde a validação isolada de cada tecnologia até o teste integrado de invasão e simulação de contingências (falha de energia e internet).

---

## 1. Matriz de Rastreabilidade dos Testes

| ID | Cenário de Teste | Tecnologias Envolvidas | Requisito Atendido | Critério de Sucesso |
| :---: | :--- | :--- | :--- | :--- |
| **TC-01** | Validação de Mensageria e Controle de Acesso IoT | MQTT, Mosquitto, ACL, TLS | Requisito 1 e 2 | Publicação com QoS 2 aceita apenas para clientes autenticados. |
| **TC-02** | Filtragem de Falsos Positivos (Árvores e Animais) | Frigate NVR, Google Coral Edge TPU, RTSP | Requisito 1 e 2 | Zero disparos para gatos e folhas; 100% de detecção para invasor humano. |
| **TC-03** | Síntese de Voz e Transmissão Multicast/SIP | Piper TTS, Asterisk PBX, SIP RTP, Fanvil | Requisito 3 | Áudio WAV sintetizado em < 500 ms e reproduzido na corneta externa a 110 dB. |
| **TC-04** | Discagem de Emergência com URA Interativa e DTMF | Asterisk, SIP Trunk, URA, Home Assistant | Requisito 4 | Chamada telefônica recebida no celular; teclas DTMF acionam ações no HA. |
| **TC-05** | Persistência Relacional e Auditoria de Eventos | MySQL 8.0, Triggers, DDL | Requisito 6 | Registro automático de data/hora, foto, tipo e ações com integridade referencial. |
| **TC-06** | Acesso Remoto Seguro e Isolamento de VLANs | WireGuard VPN, Mikrotik Firewall, VLANs | Requisito 7 | Acesso ao Home Assistant via túnel criptografado; câmeras inacessíveis via WAN. |
| **TC-07** | Contingência Elétrica (Corte de Energia) | Nobreak Senoidal, Protocolo NUT, Docker | Requisito 8 | Sistema mantém operação contínua sem reboot por mais de 5 horas. |
| **TC-08** | Contingência de Telecomunicações (Corte de Fibra) | Mikrotik Dual-WAN, Modem 4G LTE, ICMP Watchdog | Requisito 8 | Comutação de rota em menos de 2 segundos sem perda de chamadas ativas. |
| **TC-09** | **Integração Completa (Demonstração da Disciplina)** | **ESP32 + MQTT + HA + Asterisk + TTS + MySQL** | **Requisito Mínimo e Avançado** | **Fluxo end-to-end executado em menos de 3 segundos.** |

---

## 2. Testes Unitários e Funcionais por Tecnologia

### Teste TC-01: Mensageria IoT, MQTT e Controle de Acesso (ACL)
- **Objetivo:** Garantir que dispositivos não autorizados não consigam publicar eventos falsos e que a entrega dos alertas seja garantida via QoS.
- **Procedimento no Terminal do Servidor:**
  ```bash
  # 1. Teste de tentativa não autorizada (deve retornar falha de autenticação)
  mosquitto_pub -h 127.0.0.1 -p 1883 -t "residencia/seguranca/sensores/fundo_esq" -m "VIOLADO"
  # Retorno esperado: Connection Refused: not authorised

  # 2. Teste de publicação com credenciais válidas do sensor ESP32
  mosquitto_pub -h 127.0.0.1 -p 1883 -u "esp32_sensores" -P "SenhaEsp32Mqtt123!" \
    -t "residencia/seguranca/sensores/fundo_esquerda/estado" \
    -m '{"zona": "FUNDOS_ESQUERDA", "status": "VIOLADO"}' -q 2

  # 3. Teste de assinatura com o usuário do Home Assistant
  mosquitto_sub -h 127.0.0.1 -p 1883 -u "homeassistant" -P "SenhaHaMqtt123!" \
    -t "residencia/#" -v
  ```
- **Resultado Esperado:** O Home Assistant recebe a mensagem instantaneamente com confirmação de entrega QoS 2 (PUBREC, PUBREL, PUBCOMP).

---

### Teste TC-02: Supressão de Falsos Positivos com Visão Computacional Edge
- **Objetivo:** Comprovar a imunidade do sistema aos movimentos da Árvore 1 (folhas), Árvores 2 e 3 (frutos caindo) e trânsito de gatos.
- **Massa de Teste (Vídeos de Calibração injetados no stream RTSP):**
  1. *Vídeo A:* Gato caminhando pelo muro dos fundos sob a Árvore 3.
  2. *Vídeo B:* Galhos da Árvore 1 balançando sob vento forte com variação de sombra.
  3. *Vídeo C:* Pessoa pulando o muro lateral e entrando no corredor de 1,5 m.
- **Comando de Teste de Injeção de Stream (FFmpeg simulando câmera IP):**
  ```bash
  # Injeta o vídeo de teste no pipeline de detecção do Frigate
  ffmpeg -re -stream_loop -1 -i /opt/test_videos/gato_arvore3.mp4 \
    -c copy -f rtsp rtsp://127.0.0.1:8554/cam_fundos_teste
  ```
- **Verificação nos Logs do Frigate:**
  ```bash
  docker logs -f frigate | grep -E "person|cat|dog"
  ```
- **Resultado Esperado:**
  - *Vídeo A e B:* O Frigate identifica `cat` com baixa prioridade ou descarta o movimento pelas zonas de máscara configuradas. **Nenhum evento MQTT em `frigate/events` é disparado**.
  - *Vídeo C:* O acelerador Google Coral Edge TPU infere `person (score: 0.94)` em $8\text{ ms}$. O evento MQTT é gerado e o alarme é deflagrado.

---

### Teste TC-03: Síntese de Voz (TTS) e Transmissão de Áudio SIP RTP
- **Objetivo:** Validar a geração dinâmica da mensagem sonora e sua reprodução na corneta externa Fanvil PA2S.
- **Procedimento:**
  ```bash
  # 1. Execução manual da síntese via Piper TTS
  echo "Atenção: Área sob vigilância. A polícia foi acionada." | \
    piper --model pt_BR-faber-medium.onnx \
          --output_file /opt/asterisk/sounds/tts/alerta_teste.wav

  # 2. Disparo de chamada automática para o ramal da Corneta via CLI do Asterisk
  docker exec -it asterisk asterisk -rx "channel originate PJSIP/corneta-fanvil application Playback /var/lib/asterisk/sounds/tts/alerta_teste"
  ```
- **Resultado Esperado:**
  - O Asterisk estabelece a sessão SIP (código `200 OK`).
  - O áudio RTP é enviado em codec G.711 A-law sem jitter.
  - A corneta reproduz o áudio com volume audível em campo sem cortes.

---

### Teste TC-04: Discagem para o Celular com URA Interativa e DTMF
- **Objetivo:** Testar se o proprietário recebe a ligação telefônica no celular e se o sistema executa os comandos das teclas pressionadas.
- **Procedimento:**
  1. No terminal do servidor, criar um arquivo de chamada (`.call`) no spool do Asterisk:
  ```bash
  cat <<EOF > /tmp/teste_chamada.call
  Channel: PJSIP/tronco-gsm/5511999998888
  MaxRetries: 2
  RetryTime: 10
  WaitTime: 30
  Context: contexto-invasao
  Extension: disparar
  Priority: 1
  EOF

  # Move o arquivo para disparo imediato
  mv /tmp/teste_chamada.call /var/spool/asterisk/outgoing/
  ```
  2. Atender a ligação no celular.
  3. Pressionar a tecla **`2`** durante o menu da URA para testar o acionamento remoto da sirene.
- **Resultado Esperado:**
  - No log do Asterisk (`asterisk -rvvv`):
    ```
    -- Executing [2@contexto-invasao:1] System("PJSIP/tronco-gsm-00000001", "/opt/seguranca-residencial/scripts/acionar_sirene.sh 100")
    ```
  - O script executa com código de retorno `0` e o Home Assistant recebe o estado de ativação da sirene.

---

### Teste TC-05: Auditoria e Integridade no Banco de Dados MySQL
- **Objetivo:** Verificar se os eventos de alarme e as ações tomadas são corretamente gravados nas tabelas com chaves estrangeiras íntegras.
- **Comando de Consulta SQL no Container MySQL:**
  ```bash
  docker exec -it mysql_seguranca mysql -u seg_user -pSenhaUserDb123! seguranca_residencial -e "
  SELECT 
      o.id AS ocorrencia_id,
      o.data_hora,
      d.nome AS dispositivo,
      d.zona,
      o.tipo_evento,
      o.nivel_severidade,
      a.tipo_acao,
      a.status_execucao
  FROM ocorrencias o
  INNER JOIN dispositivos d ON o.dispositivo_id = d.id
  LEFT JOIN acoes_tomadas a ON a.ocorrencia_id = o.id
  ORDER BY o.id DESC LIMIT 5;
  "
  ```
- **Resultado Esperado:** Exibição da tabela formatada contendo data/hora exata, zona (`FUNDOS_ESQUERDA`), severidade `3` (Crítico) e ações (`CHAMADA_SIP_URA` com status `SUCESSO`).

---

### Teste TC-06: Acesso Remoto Seguro via VPN WireGuard
- **Objetivo:** Acessar o sistema de segurança de fora da residência sem portas abertas no roteador e comprovar o isolamento da rede CFTV.
- **Procedimento:**
  1. Desconectar o smartphone da rede Wi-Fi local e ativar a conexão 4G/5G.
  2. Ativar a VPN WireGuard através do aplicativo cliente oficial.
  3. Abrir o navegador no endereço interno do Home Assistant: `http://192.168.10.5:8123`.
  4. Tentar acessar diretamente o IP de uma câmera na rede CFTV (`http://192.168.20.11`).
- **Resultado Esperado:**
  - O painel do Home Assistant abre com baixa latência (handshake WireGuard confirmado).
  - A tentativa de conexão direta ao IP da câmera é **bloqueada pelo firewall**, comprovando a segregação entre as VLANs.

---

## 3. Testes de Resiliência e Tolerância a Falhas (Requisito 8)

### Teste TC-07: Falha de Energia Elétrica (Simulação de Blackout)
```mermaid
sequenceDiagram
    autonumber
    actor Operador as Testador / Banca
    participant AC as Rede Elétrica Concessionária
    participant UPS as Nobreak Senoidal (NUT)
    participant HA as Home Assistant
    participant Cam as Câmeras PoE & Servidor

    Operador->>AC: Desconecta o plugue da tomada (Corte Geral)
    AC-->>UPS: Ausência de Tensão AC
    UPS->>UPS: Comutação para Inversor / Bateria (< 4 ms)
    Note over Cam: Servidor e Câmeras PoE permanecem 100% ONLINE
    UPS->>HA: Evento NUT via USB: "ups.status: OB DISCHRG"
    HA->>HA: Ativa "Modo de Economia de Energia": Desliga luzes de cortesia
    HA->>Operador: Notifica: "Falha de Energia! Autonomia estimada: 5h20min"
```

- **Procedimento Prático:**
  1. Desligar o disjuntor de alimentação do rack ou remover o cabo de força do Nobreak.
  2. Monitorar no terminal do servidor:
     ```bash
     upsc nobreak_intelbras@localhost
     ```
  3. Verificar se algum container reiniciou ou perdeu pacotes:
     ```bash
     docker ps --format "table {{.Names}}\t{{.Status}}"
     ping -c 10 192.168.20.11 # Câmera PoE
     ```
- **Critério de Aceitação:** Zero reinicializações de hardware, perda de pacotes igual a $0\%$ e registro da ocorrência de `FALHA_ENERGIA` no MySQL.

---

### Teste TC-08: Rompimento do Link Primário (Simulação de Corte de Fibra)
- **Procedimento Prático:**
  1. Desconectar o cabo de rede da interface `ether1` (Fibra Óptica) do roteador Mikrotik.
  2. Iniciar um ping contínuo e monitorar a rota padrão:
     ```bash
     # No Mikrotik / Terminal:
     /ip route print where active
     ```
  3. Executar o script de teste de chamada telefônica ou envio de alertas.
- **Resultado Esperado:**
  - O script Netwatch detecta a perda de ping na WAN 1 em 1,5 segundo.
  - A rota padrão comuta automaticamente para `lte1` (Modem 4G).
  - O túnel WireGuard se reconecta automaticamente via DNS dinâmico e os alertas push continuam sendo entregues normalmente.

---

## 4. Roteiro Passo a Passo para Demonstração ao Vivo (Banca / Apresentação)

Para cumprir o requisito de **demonstrar pelo menos três tecnologias funcionando de forma integrada**, siga este checklist de apresentação de 5 minutos:

```
+----------------------------------------------------------------------------------------------------+
|                      ROTEIRO DE APRESENTAÇÃO PRÁTICA (5 MINUTOS)                                    |
+----------------------------------------------------------------------------------------------------+
| 1. PREPARAÇÃO (Telas Divididas no Projetor):                                                       |
|    - Terminal 1: docker logs -f frigate (Monitoramento da IA Edge Coral)                           |
|    - Terminal 2: asterisk -rvvv (Console do PBX e da URA em tempo real)                            |
|    - Navegador: Painel de Eventos do Home Assistant + Interface de Câmeras                         |
|                                                                                                    |
| 2. DISPARO DO EVENTO DE INVASÃO:                                                                   |
|    - Executar: python3 /opt/seguranca-residencial/scripts/simular_invasao.py                       |
|                                                                                                    |
| 3. OBSERVAÇÃO DOS RESULTADOS CONVERGENTES:                                                         |
|    a) [MQTT]: Mensagem publicada pelo simulador é capturada no Home Assistant.                     |
|    b) [TTS + SIP]: O Asterisk sintetiza o áudio e chama a corneta (ouvir áudio na sala).           |
|    c) [URA Telefônica]: O celular de um integrante do grupo toca ao vivo via VoIP.                 |
|    d) [DTMF]: O aluno atende no viva-voz, digita '2' e a sirene/luz de teste é acionada.          |
|    e) [MySQL]: Abrir o terminal e executar o SELECT provando a persistência no banco.              |
+----------------------------------------------------------------------------------------------------+
```

---

## 5. Script Automatizado de Verificação de Sanidade (Healthcheck)

Para facilitar a preparação antes da apresentação, crie o script `/opt/seguranca-residencial/scripts/healthcheck.sh`:

```bash
#!/bin/bash
# ==============================================================================
# Script de Verificação de Saúde dos Componentes de Redes Convergentes
# ==============================================================================

echo "=== INICIANDO HEALTHCHECK DO SISTEMA INTELIGENTE ==="
echo ""

# 1. Verifica Containers Docker
echo -n "[*] Verificando Containers Docker... "
CONTAINERS=("homeassistant" "mosquitto" "frigate" "asterisk" "mysql_seguranca" "wireguard")
for c in "${CONTAINERS[@]}"; do
    if [ "$(docker inspect -f '{{.State.Running}}' $c 2>/dev/null)" != "true" ]; then
        echo -e "\n[ERRO] Container $c está PARADO ou INEXISTENTE!"
        exit 1
    fi
done
echo "TODOS ONLINE [OK]"

# 2. Testa Conectividade com o Broker MQTT
echo -n "[*] Testando Broker Mosquitto (Porta 1883)... "
nc -z -w2 127.0.0.1 1883 && echo "PORTA ABERTA [OK]" || echo "[FALHA]"

# 3. Testa Asterisk PBX
echo -n "[*] Testando Asterisk PBX... "
docker exec asterisk asterisk -rx "core show version" > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "OPERACIONAL [OK]"
else
    echo "[FALHA]"
fi

# 4. Testa Banco de Dados MySQL
echo -n "[*] Testando Consulta ao Banco MySQL... "
docker exec mysql_seguranca mysqladmin ping -u seg_user -pSenhaUserDb123! --silent > /dev/null 2>&1
if [ $? -eq 0 ]; then
    echo "RESPONDEU [OK]"
else
    echo "[FALHA]"
fi

# 5. Testa Acelerador Coral Edge TPU
echo -n "[*] Testando Google Coral USB Accelerator... "
lsusb | grep -qi "Google Inc." || lsusb | grep -qi "Global Unichip"
if [ $? -eq 0 ]; then
    echo "DISPOSITIVO CONECTADO [OK]"
else
    echo "[ALERTA: TPU não detectada na porta USB]"
fi

echo ""
echo "=== SISTEMA PRONTO PARA OPERAÇÃO E DEMONSTRAÇÃO ==="
```
