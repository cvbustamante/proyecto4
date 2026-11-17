# Variantes (generado por scripts/collect.py)

Area y timing: yosys `stat` + nextpnr `--hx1k --package vq100 --freq 25`. Ciclos: tb/tb_perf.sv con practica.csv, 20000 ticks, periodo 100 us (R3), ventana byte_done -> DECISION.

| variante | descripcion | SB_LUT4 | LCs (de 1280) | BRAM | Fmax MHz | 25 MHz | ciclos prom | ciclos peor | IC prom | CPI | us peor | margen R3 | ciclos kernel | Ops/s kernel | speedup Amdahl | speedup medido |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| base_ref | repo base sin cambios (PC 32 bits, sin contadores) | 908 | 1077 | 12 | 45.24 | PASS | - | - | - | - | - | - | - | - | - | - |
| sw | solo software (PC 11 bits + contadores) | 897 | 1059 | 12 | 45.18 | PASS | 175.7 | 292 | 77.0 | 2.281 | 11.68 | 7.7x | 73.0 | 2.055e+06 | 1.000 | 1.000 |
| shift | shifter barato: SRL/SRA 0..7 bits | 1016 | 1184 | 12 | 44.95 | PASS | 127.7 | 246 | 54.0 | 2.364 | 9.84 | 9.2x | 25.0 | 6.000e+06 | 1.376 | 1.376 |
| ema | custom-0 emaK de 20 bits | 1022 | 1186 | 12 | 42.58 | PASS | 119.7 | 240 | 50.0 | 2.393 | 9.60 | 9.4x | 17.0 | 8.824e+06 | 1.468 | 1.468 |
| shift_full | barrel shifter completo de 32 bits | 1288 | 1453 | 12 | - | NO_PNR | - | - | - | - | - | - | - | - | - | - |
| ema_full | emaK de 32 bits, K 0..15 | 1149 | 1310 | 12 | - | NO_PNR | - | - | - | - | - | - | - | - | - | - |

NO_PNR = no cabe en la HX1K (nextpnr no logra ubicar el diseno), solo se reporta el area de yosys.
Ops/s del kernel = 6 operaciones utiles (resta, shift, suma de cada EMA) * 25 MHz / ciclos del kernel por tick.
