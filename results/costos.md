# Costo de cada bloque agregado (scripts/costos.sh, sw/echo.hex, nextpnr --freq 25)

Base: repo pochoco_soc sin cambios = 1077 LCs (results/base_ref/).

| configuracion | SB_LUT4 | LCs | BRAM | Fmax MHz |
|---|---:|---:|---:|---:|
| pc32_c32_r16 | 1033 | 1215 | 12 | 43.94 |
| pc11_c32_r0 | 893 | 1052 | 12 | 42.31 |
| pc11_c32_r16 | 897 | 1059 | 12 | 45.18 |
| pc11_c32_r32 | 921 | 1083 | 12 | 42.86 |
| pc11_c32_r16_l16 | 1021 | 1185 | 12 | 43.33 |

pcW = ancho del PC, c = bits del contador de ciclos, r = bits de instret, l = bits del registro de peor latencia.
