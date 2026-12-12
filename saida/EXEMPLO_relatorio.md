# Relatorio de medicoes da borda

Simulacao: 3600 s simulados (seed 42).

## Objetivo do Ryan: detectar invasao e separar ruido do terreno

| Metrica | Valor |
|---|---|
| Invasoes simuladas / detectadas | 3 / 3 |
| **Taxa de deteccao real** | 1.0 |
| Alertas totais | 8 |
| Alertas verdadeiros (>= 2 tipos de sensor viram o invasor) | 7 |
| Alertas por coincidencia (1 sinal do invasor + 1 de ruido) | 1 |
| Alertas falsos (so ruido virou alerta) | 0 |
| **Taxa de falsos positivos** (alertas falsos / alertas) | 0.0 (0.0/h) |
| Taxa de alertas com ruido envolvido (falsos + coincidencia) | 0.125 |
| Eventos brutos / de ruido | 221 / 180 |
| Ruido descartado pela correlacao e zonas de exclusao | 99.4% |
| Sem correlacao (baseline): falsos positivos | 81.4% (180 de 221 alertas) |

### Invasoes

| Invasor | Trajeto | Sinais brutos | Detectado | Tempo ate o alerta (s) |
|---|---|---|---|---|
| invasor_1 | portao -> porta da frente | 14 | sim | 0.0 |
| invasor_2 | divisa esquerda -> janela dos fundos (durante queda de Wi-Fi) | 14 | sim | 40.0 |
| invasor_3 | muro dos fundos -> janela dos fundos | 13 | sim | 1.0 |

### Ruido por classe

| Classe | Eventos |
|---|---|
| folha | 54 |
| fruto | 14 |
| galho | 11 |
| gato | 87 |
| nenhum | 14 |

## Latencia

| Trecho | Media (ms) | p95 (ms) | Amostras |
|---|---|---|---|
| Evento fisico -> publicacao no broker | 8.8 | 20.2 | 196 |
| Evento fisico -> ocorrencia confirmada | 10.5 | 13.9 | 5 |

_inclui a latencia simulada do enlace (Roteador); exclui eventos retidos em fila offline_

## Funcionamento offline (fila local)

- Eventos retidos na fila durante queda de Wi-Fi: **25**
- Maior atraso por fila em um alerta: **40.0 s simulados**
- Roteador (tentativas bloqueadas = Wi-Fi fora): {'enviados': 221, 'perdidos': 6, 'bloqueados_queda': 324}

## Camada de servicos (SIMULADA)

> SIMULADO: sem telefonia, sem VPN, sem MySQL. Nao substitui as medicoes do Gabriel.

- Ocorrencias recebidas: 8 · notificacoes entregues: 8 · sem atendimento: 0
- Notificacoes que ficaram na fila por queda de internet: **2** (maior atraso: 59.0 s simulados)
- Disparo da chamada simulada (media): 0.9 ms · tentativas medias: 1.0

## Video

| Camera | Resolucao | Segundos gravados | MB |
|---|---|---|---|
| cam_frente | 1080p@15fps, 1500 kbps | 140 | 26.25 |
| cam_fundos | 1080p@15fps, 1500 kbps | 282 | 52.88 |

**Estimativa: 1899 MB/dia** (SSD do servidor local (simulado; politica de retencao a definir com o Gabriel)).

### Alertas imprecisos (detalhe)

- ocorr-0006 (coincidencia) zona lateral_esq: sinais de ['intruso', 'nenhum']
