# Pochoco Trader: Proyecto 4, Arquitectura de Computadores (UAndes 2026-2)

Grupo: Constanza Bustamante, Elena Duran y Mario Messen.

Agente de inversion que corre en el Pochoco SoC (Espino Core, RV32E) sobre la Go Board
(iCE40 HX1K-VQ100). Recibe el precio por SPI tick a tick, decide en assembly y responde
comprar/vender/mantener. Partimos del repo base (https://github.com/nic0villegasc/pochoco_soc)
y lo co-disenamos: el algoritmo esta en `ref/`, el programa en `sw/trade.s` y el hardware
nuevo en `rtl/`. El informe esta en `docs/informe.md` y todos los numeros salen de `results/`.

Resumen de la version final (variante `shift`):

| | valor | de donde sale |
|---|---|---|
| tb oficial | 4/4 en R1, R2 y R3 (R3 tambien con 20000 ticks) | `results/tb_oficial/*.log` |
| equivalencia ref <-> asm | 0 diferencias en practica.csv completa y en 14 series sinteticas | `results/equivalencia/resumen.txt` |
| patrimonio en practica.csv | 10056 (20000 ticks), 7271 (2000 ticks) | `results/tb_oficial/r3_20k.log`, `default.log` |
| peor caso precio -> DECISION | 246 ciclos (R3 da 2262) | `results/tb_oficial/r3_20k.log`, `results/shift/sim_r3.log` |
| area | 1184 de 1280 LCs, 12 de 16 BRAM | `results/final/resumen.txt` |
| Fmax | 44,95 MHz (cierra a 25 MHz) | `results/final/nextpnr.log` |

## Estructura

```
rtl/                    SoC y perifericos (solo RTL sintetizable)
  pochoco_soc.v         top. Parametros de las variantes (Shifter, EmaInsn, PcW, contadores)
  pochoco_periph.v      display, LEDs, botones + contador de ciclos, instret y peor latencia
  pochoco_spi_slave.v   el del repo base, solo expone byte_done y la escritura a DECISION
  pochoco_ram.v         RAM unificada de 512 palabras (sin cambios)
rtl/espino_core/        el core. Cambios: PC de 11 bits, shifter barato, instruccion emaK
  espino_ema.v          datapath de la instruccion custom-0 emaK (variante ema)
sw/
  trade.s               el programa (variantes con -D USE_SHIFT / USE_EMA)
  trade.hex             imagen por defecto (= variante final)
  echo.s                prueba de protocolo: responde con el precio recibido
  test_isa.s, micro.s   programas de prueba (tb_isa) y micro-benchmarks (micro.s se genera)
tb/
  tb_proyecto_4.sv      tb oficial, sin modificar
  practica.csv          serie de practica
  sint/                 series sinteticas (ref/sinteticas.py)
  tb_perf.sv            copia del oficial + IC/ciclos/CPI por tick y perfil por PC
  tb_rondas.sv          dos rondas con pausa (y boton) sin resetear la placa
  tb_ema.sv, tb_alu_shift.sv, tb_periph.sv, tb_isa.sv, tb_micro.sv   tbs unitarios
tools/pochoasm.py       assembler (two-pass, RV32E + mul + custom-0)
tests/                  tests del assembler (incluye comparacion bit a bit con GNU as)
ref/                    algoritmo de referencia y analisis (Python, solo enteros)
  trade_ref.py          EL algoritmo, igual al asm decision por decision
  maestra.py            simulador de la maestra, igual a ejecutar() del tb
  explorar.py, walkforward.py, barrido_final.py, sinteticas.py, reporte.py
scripts/                build, simulacion, equivalencia, profiling y tablas
results/                logs, CSV y figuras que usa el informe
docs/                   enunciado, informe (borrador en Markdown) y checklist del 19/11
ref_p3/                 el Proyecto 3 completo, solo como referencia (no se compila)
```

## Herramientas y versiones

Sacadas con `scripts/versiones.sh` (queda en `results/versiones.txt`):

```
yosys:          Yosys 0.70+286 (git sha1 63eecf3dd, Release, Clang /usr/bin/clang++ 21.1.8)
nextpnr-ice40:  "nextpnr-ice40" -- Next Generation Place and Route (Version nextpnr-0.11.1-85-ga2c64799)
icepack:        Usage: /home/conib/oss-cad-suite/libexec/icepack [options] [input-file [output-file]] (IceStorm de oss-cad-suite 20261101)
iceprog:        Simple programming tool for FTDI-based Lattice iCE programmers. (mismo paquete)
iverilog:       Icarus Verilog version 14.0 (devel) (s20260301-794-gdfc800afd-dirty)
python3:        Python 3.11.6
matplotlib:     no instalado en este python
GNU as (tests): GNU assembler (xPack GNU RISC-V Embedded GCC x86_64) 2.43.1
python (analisis, ref/ y graficos): 3.14.3 | matplotlib 3.10.8 | numpy 2.4.4
oss-cad-suite:  20261101 (linux-x64, en WSL Ubuntu)
```

Todo lo de hardware (yosys, nextpnr, icestorm, iverilog) es el oss-cad-suite 2026-11-01 en
WSL Ubuntu. Los scripts de analisis y graficos (`ref/`, `scripts/collect.py`,
`scripts/profile.py`) necesitan un python3 con matplotlib; nosotros usamos el de Windows.
El oss-cad-suite trae su propio python3 sin matplotlib, que alcanza para el assembler, los tests
y los scripts de simulacion. Antes de correr cualquier cosa de hardware:

```bash
source ~/oss-cad-suite/environment
```

## Ensamblar

```bash
python3 tools/pochoasm.py sw/trade.s -o sw/trade.hex                 # variante final (shift)
python3 tools/pochoasm.py sw/trade.s -o sw.hex -D USE_SHIFT=0        # solo software
python3 tools/pochoasm.py sw/trade.s -o ema.hex -D USE_SHIFT=0 -D USE_EMA=1
python3 tools/pochoasm.py sw/trade.s -o x.hex --listing x.lst --symbols x.sym   # listado y simbolos
```

`pochoasm.py` acepta RV32E completo, `mul`, `emaK` (custom-0), pseudo-instrucciones (`li la mv
not neg nop j jr ret call beqz bnez bgt ble ...`), `.equ .word .space .align .if/.else/.endif`,
`-D NOMBRE=valor` y `--max-words` (512 por defecto, da error si no cabe). Tests:

```bash
python3 -m unittest discover -s tests -v
```

Si encuentra `riscv64-unknown-elf-as` o `riscv-none-elf-as` en el PATH (nosotros usamos el xPack
14.2.0-3), compara bit a bit todas las instrucciones, las pseudo y `trade.s` completo contra GNU as.
Unica diferencia a proposito: `call` es un solo `jal ra` (GNU usa `auipc`+`jalr`), con 2 KB de RAM
siempre alcanza.

## Testbenches

Tb oficial, exactamente como lo pide el enunciado (R3, 2000 ticks):

```bash
python3 tools/pochoasm.py sw/trade.s -o sw/trade.hex
iverilog -g2012 -s tb_proyecto_4 -o /tmp/tb_p4 $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_proyecto_4.sv
vvp -n /tmp/tb_p4
```

Las tres rondas (copia el tb a `build/` cambiando solo `PERIODO_NS` y `NTICKS`, el original no se toca):

```bash
scripts/run_tb_oficial.sh                     # sin argumentos: las 4 de abajo seguidas
scripts/run_tb_oficial.sh r1 10000000 200     # R1 (200 ticks: 10 ms simulados por tick es lento)
scripts/run_tb_oficial.sh r2 1000000 2000     # R2
scripts/run_tb_oficial.sh r3_20k 100000 20000 # R3 con la serie completa
```

Iverilog simula unos 50 mil ciclos por segundo, asi que R3 con 20000 ticks (50 M ciclos) tarda
del orden de 15-20 minutos.

Testbenches unitarios (self-checking, imprimen PASS/FAIL):

```bash
scripts/run_unit_tbs.sh          # tb_ema, tb_alu_shift, tb_periph y tb_isa
scripts/micro.sh                 # tabla de ciclos por instruccion -> results/micro.md
scripts/check_rondas.sh r2_r3 1000000 20000000 100000 0   # cambio de ronda (T1, pausa, T2, boton)
```

Mediciones por tick de una variante (IC, ciclos, CPI, us y perfil por PC):

```bash
scripts/sim_variant.sh shift tb/practica.csv 100000 20000 r3
# -> results/shift/perf_r3.csv, prof_r3.csv, dec_r3.csv, sim_r3.log
```

## Algoritmo de referencia y equivalencia

```bash
python3 ref/trade_ref.py                          # practica.csv completa: patrimonio, ordenes, perdida max, referencias
python3 ref/trade_ref.py --n 2000 --csv decisiones_ref.csv
python3 ref/reporte.py                            # tablas y figuras de results/algoritmo/
python3 ref/explorar.py; python3 ref/walkforward.py; python3 ref/barrido_final.py   # barridos (minutos)
scripts/check_equiv.sh                            # ref vs RTL: practica (tb oficial) + sinteticas
```

`check_equiv.sh` compara `decisiones.csv` del tb oficial (R3, 20000 ticks) con `decisiones_ref.csv`
y cada serie de `tb/sint/` corrida en `tb_perf.sv` con `+SERIE=`. Tiene que dar 0 diferencias.

## Sintetizar y programar

```bash
make                              # variante final con sw/trade.hex, y la programa con iceprog
make bin                          # solo el bitstream (build/final/pochoco_soc.bin)
scripts/build_variant.sh shift    # cualquier variante: sw, shift, ema, shift_full, ema_full, final
iceprog build/final/pochoco_soc.bin
```

`nextpnr` corre con `--freq 25` (sin eso chequea a 12 MHz) y deja el reporte en `results/<variante>/`.
`build_variant.sh` deja el resumen (LUTs, LCs, BRAM, Fmax, timing) en `results/<variante>/resumen.txt`.
Desde WSL, `iceprog` necesita el USB de la Go Board pasado con `usbipd`; si no, programar desde
Windows con el oss-cad-suite de Windows.

## Reproducir tablas y graficos

```bash
scripts/micro.sh                                  # results/micro.md
for v in sw shift ema; do scripts/sim_variant.sh $v tb/practica.csv 100000 20000 r3; done
for v in sw shift ema shift_full ema_full final; do scripts/build_variant.sh $v; done
python3 scripts/profile.py                        # results/profiling.md (secciones y Amdahl)
python3 scripts/collect.py                        # results/variants.{csv,md}, roofline.png, histograma_ciclos.png
python3 ref/reporte.py                            # results/algoritmo/
```

## Mapa de memoria

| direccion | que es |
|---|---|
| `0x0000_0000` - `0x0000_07FF` | RAM unificada, 512 palabras (codigo y datos) |
| `0x8000_0000` | perifericos (`data_addr[31] & ~data_addr[16]`) |
| `0x8001_0000` | esclavo SPI (`data_addr[31] & data_addr[16]`) |

Perifericos (`rtl/pochoco_periph.v`, se decodifica solo `off[2:0]`, asi que hay alias cada 32 B):

| offset | R/W | registro |
|---|---|---|
| `0x00` | W | display: byte en hex en los dos 7 segmentos |
| `0x04` | W | LEDs |
| `0x08` | R | botones (sincronizados con 2 FF) |
| `0x0C` | R | contador de ciclos, 32 bits, free-running |
| `0x10` | R | instrucciones retiradas, 16 bits (`PerfRetW`) |
| `0x14` | R/W | peor latencia byte_done -> DECISION en ciclos (solo si `PerfLatW > 0`; en la final esta apagado porque no cabe, ver informe). Escribir lo borra |

SPI (`rtl/pochoco_spi_slave.v`, sin cambios de comportamiento):

| offset | R/W | registro |
|---|---|---|
| `0x00` | R | STATUS: bit0 = precio nuevo, bit1 = CS activo |
| `0x04` | R | PRICE (leerlo limpia el bit0 de STATUS) |
| `0x08` | W | DECISION: `[7:6]` 00 mantener, 01 comprar, 10 vender; `[5:0]` cantidad |

Datos de `sw/trade.s` (al final de la imagen, despues del codigo; en la final el codigo ocupa
`0x000`-`0x30F`):

| direccion | variable |
|---|---|
| `0x310` | `tmp` (para p<<8 y para los >> con lh) |
| `0x314` | `n`, ticks desde el reset (satura en 16) |
| `0x318` | `largo`, objetivo 1 = comprado |
| `0x31C` | `tlast`, contador de ciclos del tick anterior |
| `0x320` | `lim`, 8 x periodo anterior (deteccion de ronda nueva) |
| `0x324` | `skip` |
| `0x328` - `0x343` | `tab[0..6]` = p << k |

## Pines (goboard.pcf)

PMOD: SCLK 62, MISO 63, MOSI 64, CS_n 65. Reloj 15 (25 MHz). LEDs 56, 57, 59, 60.
Botones 53, 51, 54, 52. Los 7 segmentos como en el repo base.

LEDs en la version final: LED0 objetivo largo, LED1 tenemos acciones, LED2 warm-up,
LED3 se mando una orden en este tick. Display: ultimo precio recibido en hex.
Cualquier boton hace soft reset (DECISION a 0x00 y reinicia la copia de caja y acciones).

## Variantes de hardware

Se eligen con parametros de `pochoco_soc` (en sintesis con `chparam`, en simulacion con
`tb_perf.sv`) y con `-D` en el assembler. La tabla esta en `scripts/variantes.sh`. El default
del RTL y de `trade.s` es la variante final.

| variante | `Shifter` | `EmaInsn` | `trade.s` |
|---|---|---|---|
| `sw` | 0 (shifts = ADD, como el base) | 0 | `-D USE_SHIFT=0` |
| `shift` (**final**) | 2 (SRL/SRA de 0..7 bits) | 0 | `-D USE_SHIFT=1` (default) |
| `ema` | 0 | 2 (emaK de 20 bits) | `-D USE_SHIFT=0 -D USE_EMA=1` |
| `shift_full` | 1 (barrel de 32 bits) | 0 | solo para medir area: no cabe |
| `ema_full` | 0 | 1 (emaK de 32 bits) | solo para medir area: no cabe |

En todas, el PC es de 11 bits (`PcW`), porque con 2 KB de RAM no hace falta mas, y eso libera
156 LCs (ver `results/costos.md`).

## Limitaciones conocidas

- No probado en la placa todavia: el POR, la deteccion de ronda nueva y el boton estan
  verificados solo en simulacion (`results/por/`, `results/rondas/`). Se prueba el 19/11 (`docs/checklist_19nov.md`).
- La deteccion de ronda nueva necesita una pausa > 8 periodos entre rondas. Si la maestra no
  hace pausa, hay que apretar un boton entre rondas.
- El shifter de la final solo hace shifts a la derecha de 0 a 7 bits (`shamt[4:3]` se ignoran) y
  `slli`/`sll` siguen ejecutandose como ADD. Esta bien para `trade.s`, pero no es RV32E estandar.
- `emaK` (variante `ema`) usa un datapath de 20 bits: es exacta si los operandos caben en 19 bits
  con signo (el caso de EMAs Q8 de precios de 8 bits).
- El registro de peor latencia en hardware (`PerfLatW`) existe pero va apagado en la final: suma
  126 LCs y no cabe junto con el shifter. La latencia se mide en el tb.
- `instret` es de 16 bits: sirve para medir por tick (las diferencias), no para contar todo un run.
- R1 se corre en el tb oficial con 200 ticks (no 2000): a 10 ms por tick iverilog tardaria horas.
- El algoritmo no tiene ventaja sobre comprar y mantener en series alcistas fuertes (ver informe):
  es la parte del trade-off que elegimos aceptar.
