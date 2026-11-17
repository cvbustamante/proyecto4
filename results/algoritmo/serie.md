# Analisis de practica.csv (ref/analisis_serie.py)

- ticks 20000, precio min 72, max 190, inicial 151, final 98
- comprar y mantener: 6695 (2000 ticks), 6497 (20000 ticks); no operar 10000
- ticks sin cambio de precio: 56.0 %
- saltos |dp| >= 5: 18: [(1556, -9), (3182, 12), (3259, -14), (4812, 5), (5071, 5), (5457, 5), (6984, 8), (9031, -5), (9197, 5), (9321, 5), (9521, 5), (9535, -5), (9665, 5), (11797, -13), (12197, -6), (12341, -5), (12411, 5), (12586, -6)]
- autocorrelacion de dp: lag 1: -0.112, lag 2: -0.017, lag 3: -0.009, lag 5: +0.003, lag 10: +0.000
- std del log-retorno a k ticks / sqrt(k): k=1: 0.0070, k=10: 0.0061, k=100: 0.0051, k=1000: 0.0054

## Retorno futuro con el lag de ejecucion

Leemos p(n), la orden se ejecuta a p(n+1). Media de p(n+1+h) - p(n+1) segun el signo de los dos
ultimos movimientos (dp(n), dp(n-1)). Unidades: precio.

| (signo dp(n), signo dp(n-1)) | casos | h=1 | h=5 | h=20 | h=100 |
|---|---:|---:|---:|---:|---:|
| (-1, -1) | 739 | +0.022 | +0.061 | +0.271 | +0.522 |
| (-1, 0) | 2252 | +0.018 | +0.015 | +0.020 | -0.167 |
| (-1, 1) | 1404 | -0.012 | +0.015 | +0.194 | +0.214 |
| (0, -1) | 2252 | -0.004 | -0.017 | +0.005 | -0.214 |
| (0, 0) | 6676 | +0.006 | -0.037 | -0.162 | -0.465 |
| (0, 1) | 2214 | +0.016 | +0.022 | -0.103 | -0.375 |
| (1, -1) | 1405 | +0.001 | +0.046 | +0.173 | +0.212 |
| (1, 0) | 2213 | -0.043 | -0.054 | -0.164 | -0.417 |
| (1, 1) | 741 | -0.089 | -0.082 | -0.140 | +0.078 |

Maximo |media| a h=1: 0.089 unidades de precio por tick.

## Sensibilidad a QMIN (algoritmo final, practica completa)

| QMIN | patrimonio | ordenes |
|---:|---:|---:|
| 1 | 9953 | 27 |
| 4 | 10056 | 22 |
| 8 | 10056 | 22 |
| 16 | 9623 | 16 |
| 32 | 10192 | 14 |
