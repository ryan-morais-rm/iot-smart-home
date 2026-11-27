# Sistema Inteligente de Segurança Residencial
## Projeto Prático de Redes Convergentes

Este repositório contém a implementação completa de um sistema convergente de segurança patrimonial residencial em um terreno de 360 m² (12m x 30m), integrando mensageria IoT, visão computacional com IA na borda, telefonia IP (SIP/Asterisk), URA interativa, banco de dados relacional e acesso seguro via VPN.

---

### Arquitetura de Tecnologias Integradas
- **Orquestração:** Home Assistant Core
- **Mensageria IoT:** Eclipse Mosquitto (MQTT e MQTT-SN)
- **Visão Computacional Edge:** Frigate NVR com suporte a Google Coral Edge TPU
- **Telefonia IP & Voz:** Asterisk PBX 20 + URA interativa com DTMF + Piper TTS
- **Banco de Dados de Auditoria:** MySQL 8.0 (DDL com histórico de ocorrências e ações)
- **Acesso Remoto Seguro:** WireGuard VPN (sem portas de CFTV abertas na WAN)
- **Infraestrutura:** Docker Compose com volumes persistentes

---

### Estrutura de Diretórios
```
.
├── config/              # Configurações de cada serviço (Asterisk, HA, Mosquitto, MySQL, Frigate, WireGuard)
├── data/                # Volumes de runtime locais (ignorado no git)
├── docs/                # Memorial descritivo, arquitetura de rede e plano de testes
├── firmware/            # Código-fonte PlatformIO para sensores ESP32
├── scripts/             # Scripts de simulação, healthcheck e watchdog Dual-WAN
├── docker-compose.yml   # Stack unificada de microsserviços
├── Makefile             # Atalhos operacionais (up, down, simulate, healthcheck)
└── .env.example         # Template de variáveis de ambiente
```

---

### Como Executar

1. **Subir os serviços:**
   ```bash
   make up
   ```

2. **Verificar a integridade do sistema:**
   ```bash
   make healthcheck
   ```

3. **Executar a simulação de invasão (Demonstração da disciplina):**
   ```bash
   make simulate
   ```

4. **Inspecionar o console do Asterisk:**
   ```bash
   make asterisk-cli
   ```

5. **Acessar o banco de dados MySQL:**
   ```bash
   make db-shell
   ```

---

### Documentação Detalhada
Para consultar o memorial de cálculo, dimensionamento de dados (MB/dia), regras anti-falso-positivo e matriz de testes, consulte os documentos na pasta `docs/`:
- `docs/memorial_descritivo.md`
- `docs/arquitetura_de_arquivos.md`
- `docs/plano_de_testes.md`
