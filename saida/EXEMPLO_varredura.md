# Varredura de parametros (calibracao)

Media de 8 seeds, 1 h simulada por execucao, 3 invasoes por execucao.

| Janela (s) | Intensidade minima do PIR nas zonas de exclusao | Taxa de deteccao | Alertas falsos / execucao | Alertas por coincidencia / execucao | Alertas / execucao |
|---|---|---|---|---|---|
| 3 | 0.0 | 1.00 | 0.00 | 0.12 | 6.8 |
| 3 | 0.3 | 1.00 | 0.00 | 0.12 | 6.8 |
| 3 | 0.5 | 1.00 | 0.00 | 0.12 | 6.8 |
| 3 | 0.7 | 1.00 | 0.00 | 0.12 | 6.8 |
| 10 | 0.0 | 1.00 | 0.00 | 0.25 | 7.0 |
| 10 | 0.3 | 1.00 | 0.00 | 0.12 | 7.0 |
| 10 | 0.5 | 1.00 | 0.00 | 0.12 | 7.0 |
| 10 | 0.7 | 1.00 | 0.00 | 0.12 | 7.0 |
| 30 | 0.0 | 1.00 | 0.00 | 1.12 | 8.0 |
| 30 | 0.3 | 1.00 | 0.00 | 0.88 | 8.0 |
| 30 | 0.5 | 1.00 | 0.00 | 0.62 | 7.6 |
| 30 | 0.7 | 1.00 | 0.00 | 0.38 | 7.4 |

Referencia **sem correlacao**: 80% dos alertas seriam falsos (todo evento bruto viraria alerta).

## Leitura dos resultados (gerada a partir dos dados)

- Menor taxa de deteccao em toda a grade: **1.00**. Neste modelo, nenhuma combinacao perdeu invasores.
- A **janela** e a alavanca principal: alertas por coincidencia (invasor + ruido) por execucao ficam em media 0.12 com 3 s e 0.75 com 30 s.
- A intensidade minima do PIR so faz diferenca visivel com janela longa: com a janela curta, a exigencia de **dois sinais independentes** (incluindo camera = pessoa) ja filtra quase todo o ruido.
- O padrao em `config/terreno.yaml` (janela 10 s, minimo 0,5) foi mantido como escolha conservadora: folga para o atraso entre sensores diferentes (ex.: PIR e contato, ~7 s no trajeto do invasor 2) sem abrir tanto a janela quanto 30 s.

**Limite:** os numeros valem para o MODELO simulado (taxas de ruido e erros do classificador definidos por nos). A deteccao de 100% reflete as premissas do modelo e nao deve ser apresentada como desempenho esperado em campo; com hardware real, os parametros teriam de ser recalibrados.
