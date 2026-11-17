# Costo por instruccion medido (sw/micro.s, 16 copias por bloque, contador de ciclos MMIO)

Overhead de medir (dos lw seguidos del contador): 3 ciclos

| instruccion | ciclos del bloque | ciclos por instruccion |
|---|---:|---:|
| add | 35 | 2.00 |
| addi | 35 | 2.00 |
| lui | 35 | 2.00 |
| lw RAM | 51 | 3.00 |
| lh RAM | 51 | 3.00 |
| lw MMIO | 51 | 3.00 |
| sw RAM | 35 | 2.00 |
| sb RAM | 35 | 2.00 |
| beq no tomado | 35 | 2.00 |
| beq tomado | 51 | 3.00 |
| jal | 51 | 3.00 |
| jalr | 83 | 3.00 |
| srai (variante shift) | 35 | 2.00 |
| ema4 (variante ema) | 35 | 2.00 |
