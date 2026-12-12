# Roteiro de apresentação (≈ 7 min)

## Antes de entrar na sala
```bash
docker compose build          # fazer antes: na sala so o "up"
docker compose up -d mosquitto gateway ha-sim logger display servicos-sim
docker compose logs -f display        # deixar esta janela aberta, projetada
```
Plano B se o Docker falhar: `python -m borda.dryrun` (mesma lógica, sem broker).

## Sequência

| Min | O que mostrar | O que falar |
|---|---|---|
| 0:00 | Escopo: partes independentes. Eu apresento a borda; a camada de serviços aqui é **simulada** (dizer isso logo no início). Problema: terreno 12×30 m, 3 árvores, gatos/folhas/frutos | "O desafio não é detectar movimento, é separar invasão de ruído." |
| 1:00 | `docs/ARQUITETURA.md` (diagrama) | Duas camadas, um contrato (`CONTRATO.md`). Broker é o ponto de encontro. |
| 2:00 | Planta ASCII + tabela de IPs/firewall (saída do `edge-sim`) | Roteador virtual: VLAN IoT, câmeras em segmento próprio, IoT sem rota para a internet. |
| 2:30 | `docker compose run --rm edge-sim` com o display ao lado | Rodar 1 h simulada em ~30 s. Apontar: eventos por zona, 🚨 alertas, 💡 refletores, 📞 URA. |
| 4:00 | **Queda de Wi-Fi** (📡 DOWN/UP) no invasor 2 e **queda de internet** no invasor 3 | "Wi-Fi fora: os nós guardam na fila local e reenviam. Internet fora: a dissuasão local (sirene/refletor) continua; só a ligação fica na fila." |
| 5:00 | `saida/relatorio.md`, `saida/varredura.md` e `sqlite3 saida/historico.db "select * from ocorrencias"` | Detecção real, falsos positivos, **baseline sem correlação** (ex.: ~80% de falso) vs. com correlação (~0%), latência, MB/dia. |
| 6:00 | Código: `decisao.py` (Strategy) e `dispositivos.py` (POO) | Regra de correlação trocável; transporte abstrato (MQTT × MQTT-SN). |
| 6:45 | Encerramento + limitações | Ser transparente: o que é real × simulado (README). |

## Perguntas prováveis e respostas

**"Cadê a ligação telefônica / a VPN?"**
Essa é a parte do Gabriel e foi definida como independente. Aqui há uma simulação mínima (texto de TTS, URA sorteada, SQLite) só para fechar a cadeia e medir a borda. A VPN não está implementada. Detalhes em `docs/DOCUMENTO_FINAL.md`.

**"Isso é um Home Assistant de verdade?"**
A decisão roda em Python, no papel do HA (testável por unidade). O container real do HA está no compose (`--profile ha`) assinando os mesmos tópicos, como painel. A lógica de correlação está em `decisao.py`.

**"MQTT-SN é de verdade?"**
O papel está implementado (nó → UDP → gateway → MQTT), mas com um datagrama simplificado, não o binário completo do MQTT-SN. Evolução: trocar o gateway pelo Eclipse Paho/RSMB; os dispositivos não mudam (Transporte abstrato).

**"Como vocês mediram falso positivo sem hardware?"**
Cada evento simulado carrega o rótulo de verdade (`gt_classe`). A decisão não lê esse campo; só o módulo de métricas. Com seed fixa, o experimento é reprodutível.

**"Os números valem para a vida real?"**
Valem para o modelo (taxas de gato/folha, erros do classificador de câmera estão em `terreno.yaml` e `dispositivos.py`). Servem para comparar configurações; para valores reais seria preciso calibrar com hardware.

**"O que acontece sem internet?"**
Toda a borda é local (LAN). Wi-Fi fora → fila local no nó. A fila de notificações real seria da camada de serviços; aqui há uma versão simulada que reenvia quando a internet volta.
