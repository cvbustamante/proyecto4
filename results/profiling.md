# Profiling de trade.s (tb_perf, practica.csv, 20000 ticks, R3)

### Variante `sw` (20000 ticks, ventana precio -> DECISION)

| seccion | ciclos en ventana | % ventana | ciclos totales | % total | instr. retiradas |
|---|---:|---:|---:|---:|---:|
| polling | 259921 | 7.4 | 46105557 | 92.2 | 17731368 |
| leer precio y ciclos | 120000 | 3.4 | 120000 | 0.2 | 40000 |
| ronda nueva | 679989 | 19.3 | 679989 | 1.4 | 279995 |
| contabilidad (aplicar orden) | 61335 | 1.7 | 61335 | 0.1 | 20591 |
| EMAs (kernel) | 1460003 | 41.5 | 1460003 | 2.9 | 680002 |
| warm-up y senal | 598288 | 17.0 | 598288 | 1.2 | 260905 |
| decidir + sw DECISION | 333938 | 9.5 | 373938 | 0.7 | 176972 |
| display, LEDs, boton | 0 | 0.0 | 600022 | 1.2 | 260022 |
| tabla p<<k (contabilidad) | 682 | 0.0 | 682 | 0.0 | 330 |
| reset | 0 | 0.0 | 23 | 0.0 | 11 |
| **total** | 3514156 | 100 | 49999837 | 100 | |

### Variante `shift` (20000 ticks, ventana precio -> DECISION)

| seccion | ciclos en ventana | % ventana | ciclos totales | % total | instr. retiradas |
|---|---:|---:|---:|---:|---:|
| polling | 260020 | 10.2 | 47065557 | 94.1 | 18100599 |
| leer precio y ciclos | 120000 | 4.7 | 120000 | 0.2 | 40000 |
| ronda nueva | 679989 | 26.6 | 679989 | 1.4 | 279995 |
| contabilidad (aplicar orden) | 61335 | 2.4 | 61335 | 0.1 | 20591 |
| EMAs (kernel) | 500003 | 19.6 | 500003 | 1.0 | 220002 |
| warm-up y senal | 598288 | 23.4 | 598288 | 1.2 | 260905 |
| decidir + sw DECISION | 333938 | 13.1 | 373938 | 0.7 | 176972 |
| display, LEDs, boton | 0 | 0.0 | 600022 | 1.2 | 260022 |
| tabla p<<k (contabilidad) | 682 | 0.0 | 682 | 0.0 | 330 |
| reset | 0 | 0.0 | 23 | 0.0 | 11 |
| **total** | 2554255 | 100 | 49999837 | 100 | |

### Variante `ema` (20000 ticks, ventana precio -> DECISION)

| seccion | ciclos en ventana | % ventana | ciclos totales | % total | instr. retiradas |
|---|---:|---:|---:|---:|---:|
| polling | 260017 | 10.9 | 47225557 | 94.5 | 18162137 |
| leer precio y ciclos | 120000 | 5.0 | 120000 | 0.2 | 40000 |
| ronda nueva | 679989 | 28.4 | 679989 | 1.4 | 279995 |
| contabilidad (aplicar orden) | 61335 | 2.6 | 61335 | 0.1 | 20591 |
| EMAs (kernel) | 340003 | 14.2 | 340003 | 0.7 | 140002 |
| warm-up y senal | 598288 | 25.0 | 598288 | 1.2 | 260905 |
| decidir + sw DECISION | 333938 | 13.9 | 373938 | 0.7 | 176972 |
| display, LEDs, boton | 0 | 0.0 | 600022 | 1.2 | 260022 |
| tabla p<<k (contabilidad) | 682 | 0.0 | 682 | 0.0 | 330 |
| reset | 0 | 0.0 | 23 | 0.0 | 11 |
| **total** | 2394252 | 100 | 49999837 | 100 | |

### Amdahl (base: variante `sw`, kernel = EMAs, caso promedio por tick)

Fraccion del kernel en la ventana: f = 1460003 / 3514156 = 0.415

| variante | ciclos kernel por tick | s del kernel | speedup predicho 1/((1-f)+f/s) | ciclos promedio por tick | speedup medido (prom.) | peor caso | speedup medido (peor) |
|---|---:|---:|---:|---:|---:|---:|---:|
| sw | 73.0 | 1.00 | 1.000 | 175.7 | 1.000 | 292 | 1.000 |
| shift | 25.0 | 2.92 | 1.376 | 127.7 | 1.376 | 246 | 1.187 |
| ema | 17.0 | 4.29 | 1.468 | 119.7 | 1.468 | 240 | 1.217 |

Limite de Amdahl con s -> infinito: 1.711
