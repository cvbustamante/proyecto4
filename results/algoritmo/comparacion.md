# Algoritmo vs referencias (ref/reporte.py)

Parametros: EMA rapida 2^-4, lenta 2^-7, entrada 2^-5, salida 2^-4, QMIN 8, warm-up 16.

| serie | p0 | p final | patrimonio | ordenes | comisiones | perdida max | no operar | comprar y mantener | perdida max CyM | vs CyM | vs no operar |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| practica (20000) | 151 | 98 | 10056 | 22 | 110 | 5886 | 10000 | 6497 | 7788 | +3559 | +56 |
| practica (primeros 2000, como el tb) | 151 | 101 | 7271 | 4 | 20 | 3727 | 10000 | 6695 | 4620 | +576 | -2729 |
| practica [0, 2000) | 151 | 101 | 7271 | 4 | 20 | 3727 | 10000 | 6695 | 4620 | +576 | -2729 |
| practica [2000, 4000) | 100 | 106 | 11036 | 6 | 30 | 2525 | 10000 | 10589 | 3366 | +447 | +1036 |
| practica [4000, 6000) | 106 | 122 | 13845 | 2 | 10 | 3616 | 10000 | 11499 | 3107 | +2346 | +3845 |
| practica [6000, 8000) | 122 | 124 | 9315 | 2 | 10 | 1275 | 10000 | 10157 | 1377 | -842 | -685 |
| practica [8000, 10000) | 124 | 164 | 11871 | 2 | 10 | 2232 | 10000 | 13195 | 2480 | -1324 | +1871 |
| practica [10000, 12000) | 164 | 167 | 9491 | 1 | 5 | 1008 | 10000 | 10175 | 1080 | -684 | -509 |
| practica [12000, 14000) | 166 | 142 | 8850 | 2 | 10 | 2052 | 10000 | 8555 | 2820 | +295 | -1150 |
| practica [14000, 16000) | 142 | 138 | 10000 | 0 | 0 | 0 | 10000 | 9715 | 1120 | +285 | +0 |
| practica [16000, 18000) | 138 | 123 | 9240 | 2 | 10 | 1725 | 10000 | 8915 | 1656 | +325 | -760 |
| practica [18000, 20000) | 123 | 98 | 11318 | 2 | 10 | 1265 | 10000 | 7970 | 4293 | +3348 | +1318 |
| sintetica alcista, 20000 ticks (prom. 10) | - | - | 17526 | 20 | 99 | 8195 | 10000 | 22384 | 8700 | -4857 | +7526 |
| sintetica alcista, 2000 ticks (prom. 10) | - | - | 10816 | 4 | 18 | 2250 | 10000 | 11664 | 2481 | -848 | +816 |
| sintetica bajista, 20000 ticks (prom. 10) | - | - | 4454 | 34 | 168 | 8876 | 10000 | 4059 | 9757 | +395 | -5546 |
| sintetica bajista, 2000 ticks (prom. 10) | - | - | 9840 | 3 | 16 | 2709 | 10000 | 9818 | 3540 | +23 | -160 |
| sintetica lateral, 20000 ticks (prom. 10) | - | - | 10172 | 25 | 124 | 7932 | 10000 | 10338 | 8049 | -165 | +172 |
| sintetica lateral, 2000 ticks (prom. 10) | - | - | 9989 | 3 | 16 | 2138 | 10000 | 10064 | 2733 | -74 | -11 |
| sintetica saltos, 20000 ticks (prom. 10) | - | - | 8512 | 18 | 88 | 6808 | 10000 | 9398 | 7821 | -886 | -1488 |
| sintetica saltos, 2000 ticks (prom. 10) | - | - | 9871 | 3 | 14 | 1965 | 10000 | 10305 | 2224 | -434 | -129 |
| sintetica volatil, 20000 ticks (prom. 10) | - | - | 6495 | 72 | 360 | 11990 | 10000 | 8887 | 13062 | -2393 | -3505 |
| sintetica volatil, 2000 ticks (prom. 10) | - | - | 9863 | 6 | 32 | 3695 | 10000 | 10043 | 4875 | -181 | -137 |
| sintetica tranquila, 20000 ticks (prom. 10) | - | - | 9012 | 2 | 10 | 4736 | 10000 | 8882 | 4817 | +130 | -988 |
| sintetica tranquila, 2000 ticks (prom. 10) | - | - | 9938 | 1 | 5 | 704 | 10000 | 9813 | 1575 | +124 | -62 |
| sintetica regimenes, 20000 ticks (prom. 10) | - | - | 11352 | 25 | 124 | 7931 | 10000 | 8338 | 10453 | +3014 | +1352 |
| sintetica regimenes, 2000 ticks (prom. 10) | - | - | 10077 | 2 | 12 | 2015 | 10000 | 10218 | 2591 | -141 | +77 |

Segmentos de 2000 de la practica: le gana a comprar y mantener en 7 de 10, promedio vs CyM +477, promedio vs no operar +224.

## Walk-forward de la familia final (81 configuraciones, partiendo plano)

Mitades: A = ticks 0-9999 (comprar y mantener 10853), B = ticks 10000-19999 (comprar y mantener 6035).

| configuracion (f, s, m_in, m_out) | W en A | W en B |
|---|---:|---:|
| mejor en A: (5, 7, 4, 3) | 17453 | 10133 (validacion) |
| mejor en B: (5, 8, 4, 3) | 9935 (validacion) | 10414 |
| la elegida: (4, 7, 5, 4) | 12004 | 7917 |
| mediana de las 81 | 10562 | 7339 |
