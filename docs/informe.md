# Proyecto 4: Pochoco Trader

Arquitectura de Computadores, UAndes 2026-2. Grupo: Constanza Bustamante, Elena Duran y Mario Messen.

Este borrador sigue el orden de la rubrica: algoritmo (1,0), assembly y mediciones (0,8) y
co-diseno (1,2). Todos los numeros salen de archivos de `results/`, y al lado de cada tabla esta
el archivo y el script que la generan.

## 0. Lo que medimos antes de empezar

Antes de disenar nada revisamos el RTL del repo base, el tb oficial y la serie de practica, y
medimos lo que habia. Varias cosas no eran como suponiamos:

- **Microarquitectura de Espino.** Medimos el costo de cada tipo de instruccion con
  micro-benchmarks: 16 copias de la instruccion entre dos lecturas del contador de ciclos
  (`scripts/micro.sh`, `results/micro.md`). ALU, `lui`, stores y branch no tomado cuestan
  **2 ciclos**. Loads (de RAM o MMIO), branch tomado, `jal` y `jalr` cuestan **3**. El CPI base
  es 2 porque el register file son dos `SB_RAM40_4K` de lectura sincrona y cada instruccion espera
  un ciclo (`ops_valid_q`). Los loads esperan uno mas (`busy` de la LSU) y los saltos meten una
  burbuja (`pc_set`). No hay hazards de datos: el RF se escribe en el commit y la siguiente
  instruccion lee un ciclo despues.
- **Area.** El SoC base sin cambios usa **1077 de 1280 LCs (84 %)** y **12 de 16 BRAM**, no 8:
  la RAM de 512 palabras tiene dos puertos de lectura (instrucciones y datos), asi que yosys la
  duplica (8 BRAM) y el RF usa 4 mas (`results/base_ref/`). Quedan ~200 LCs para todo lo que
  queramos agregar. Esa fue la restriccion que mas peso en el co-diseno.
- **POR.** Con un POR unico de 8 bits (256 ciclos) se pierde el tick 0 y el tb oficial igual da
  4/4 (`results/por/por8_unico.log`). La razon: `cs_sync` sale del reset en `111`, la maestra ya
  bajo CS (4 us), asi que al soltar el reset se ve un `cs_assert` en la mitad del byte, que pone
  `bit_cnt` en 0 cuando ya pasaron 5 bits. Lo separamos en dos resets: el SPI y los perifericos con
  16 ciclos (como el base, antes de que baje CS) y el core con 256 ciclos (10,2 us), para darle tiempo
  a las BRAM de la iCE40 despues de configurar. El precio que llega mientras el core esta en reset
  queda en PRICE con el flag en 1, asi que no se pierde (`results/por/por_separado.log`: en el tick 1
  la maestra recibe 0x97 = 151 = p(0)).
- **El tb.** Ademas de lo que dice el enunciado, la venta pide `caja + q*p >= 5`. La referencia
  lo modela igual.

## 1. Algoritmo (ref/)

### 1.1 Que tiene la serie

`practica.csv`: 20000 ticks, precio entre 72 y 190, parte en 151 y termina en 98 (bajista).
Comprar y mantener da 6695 con 2000 ticks y 6497 con 20000; no operar da 10000. El 56 % de los
ticks no cambia de precio y hay 18 saltos de magnitud >= 5. La autocorrelacion de los retornos a
lag 1 es -0,112 y a lag 2 ya es -0,017.

Todo esto esta en `results/algoritmo/serie.md` (`python3 ref/analisis_serie.py`).
La volatilidad del log-precio a k ticks, dividida por raiz(k), da 0,0070 (k=1), 0,0061 (10),
0,0051 (100) y 0,0054 (1000). O sea, a escalas largas se comporta como un paseo aleatorio con
sigma ~0,0052 por tick, y el lag 1 negativo es ruido de redondeo a enteros. Lo importante es
el **lag de ejecucion**: decidimos con p(n) y la orden se ejecuta a p(n+1), asi que la ganancia
empieza a contar desde p(n+1). Medimos el retorno futuro condicionado a los dos ultimos movimientos,
ya con ese lag, y no pasa de 0,09 unidades de precio por tick. Con ~66 acciones son ~6 dolares,
contra 10 de comisiones por ida y vuelta. **No hay ventaja de corto plazo que se pueda capturar.**

### 1.2 Que probamos

Todo con el simulador exacto de la maestra (`ref/maestra.py`, igual a `ejecutar()` del tb: lag de
un tick, recortes, comision solo si q > 0, repeticion de la ultima decision) y aritmetica entera.

1. Barrido amplio (`ref/explorar.py`, 388 configuraciones, `results/algoritmo/barrido.csv`): cruce
   de EMAs con histeresis absoluta, precio contra EMA, pendiente de una EMA (momentum suavizado),
   MACD y canal de ruptura. Cada una se evaluo en la practica completa, en sus 10 segmentos de 2000
   ticks y en 35 series sinteticas.
2. Lo rapido pierde siempre por comisiones y whipsaws: precio contra EMA de 2^5 da entre 762 y
   7380 en la practica, con hasta 878 ordenes. Lo que gana en la practica no gana en las sinteticas:
   el MACD 7/8/7 da 15922 en la practica pero queda en -846 contra comprar y mantener en las
   sinteticas. Ese pico es sobreajuste.
3. La zona estable es un cruce de EMAs lento. Ademas la histeresis absoluta (en unidades de precio)
   no sirve si la serie oculta esta a otra escala, asi que la pasamos a **relativa**: compara
   `d * 2^m` con `B`. En assembly eso son m sumas y un branch.
4. Familia final (`ref/barrido_final.py`, 162 configuraciones): EMAs 2^-f y 2^-s, umbral de entrada
   2^-m_in, umbral de salida 2^-m_out, partiendo plano o comprado.

### 1.3 El algoritmo elegido

```
P = p * 256 (Q8)
A += (P - A) >> 4        EMA rapida (~16 ticks)
B += (P - B) >> 7        EMA lenta (~128 ticks)
d = A - B
si d * 32 >  B: objetivo = largo       (A sobre B en mas de 3,1 %)
si d * 16 < -B: objetivo = plano       (A bajo B en mas de 6,25 %)
largo: comprar 63 si caja - 5 >= 8 p   plano: vender 63 si tenemos acciones   si no: 0x00
```

La idea es seguir la tendencia lenta: quedarse comprado mientras sube y fuera mientras baja. La
histeresis es **asimetrica**: entra con +3,1 % pero solo sale con -6,25 %. Asi el algoritmo pasa
mas tiempo comprado, se parece mas a comprar y mantener cuando no hay una bajada clara y hace menos
whipsaws. Parte plano. Los primeros 16 ticks despues de un reset no opera (warm-up), pero en
practica eso casi no importa, porque las dos EMAs parten en el mismo precio y no hay senal hasta
que el precio se mueve un 3 %.

**Por que estos parametros y no el pico.** Ordenamos por `(exceso promedio en los segmentos de 2000
+ exceso promedio en las sinteticas) / 2` y NO metimos la practica completa en el objetivo
(`results/algoritmo/barrido_final.csv`, columna `obj`). El maximo, (4, 7, 6, 4) con +850 en los
segmentos, esta en el borde del rango que exploramos (m_in = 6), asi que no sabemos que pasa al lado.
(4, 7, 5, 4) esta en el centro de la zona: sus cuatro vecinos dan entre +318 y +850 en los segmentos,
y todas las celdas de las EMAs 2^-4/2^-7 dan positivo (`results/algoritmo/sensibilidad.png`).
Las configuraciones que mas puntuan con m_out = 3 son degeneradas: hacen 1 o 2 ordenes en 20000
ticks, o sea, son comprar y mantener disfrazado.

**Walk-forward** (`results/algoritmo/comparacion.md`):

| configuracion (f, s, m_in, m_out) | W en A (ticks 0-9999) | W en B (ticks 10000-19999) |
|---|---:|---:|
| mejor en A: (5, 7, 4, 3) | 17453 | 10133 (validacion) |
| mejor en B: (5, 8, 4, 3) | 9935 (validacion) | 10414 |
| la elegida: (4, 7, 5, 4) | 12004 | 7917 |
| mediana de las 81 | 10562 | 7339 |
| comprar y mantener | 10853 | 6035 |

La elegida no es la mejor en ninguna mitad. Le gana a comprar y mantener en las dos y queda sobre
la mediana. La mejor de A valida bien en B, pero hace 2 ordenes en toda la serie: acerto una sola
entrada y una sola salida, y eso no lo queremos apostar en tres series ocultas.

### 1.4 Cantidad q y contabilidad propia

- **Cuanto comprar.** Todo o nada. Con caja 10000 y p < 158 caben mas de 63 acciones, asi que entrar
  completo puede tomar 2 o 3 ordenes (2 o 3 comisiones). Lo aceptamos porque solo pasa al entrar.
  Para no pagar 5 dolares por 2 o 3 acciones, solo se manda "comprar 63" si `caja - 5 >= 8 p`
  (QMIN = 8): la orden residual mas chica cuesta como mucho 0,6 % en comision (a p = 100). En la
  practica, QMIN = 1, 4, 8, 16 y 32 dan 9953, 10056, 10056, 9623 y 10192 (`results/algoritmo/serie.md`).
  Las diferencias son de una o dos ordenes, asi que nos quedamos con 8 sin buscarle el optimo.
- **Copia propia de caja y acciones.** El programa repite exactamente la cuenta de la maestra con la
  orden que mando y el precio que acaba de llegar (que es el de ejecucion). La division
  `q = (caja - 5) / p` solo hace falta cuando la compra no alcanza para 63, y la caja nueva es justo
  el resto de esa division: `caja - q p - 5 = disp - q p`.
- **Robustez si la copia se desalinea.** Al estar plano siempre se manda "vender 63" mientras la copia
  diga que hay acciones, y si la maestra no tiene, vender es gratis. Comprar sin plata tambien es
  gratis. Lo peor que puede pasar es quedar algo menos invertido.

### 1.5 Entre rondas

- **Deteccion automatica.** Si el hueco entre dos precios (contador de ciclos MMIO) es mayor que 8
  veces el periodo anterior, se asume ronda nueva: la copia vuelve a 10000/0, se reinician las EMAs
  y empieza el warm-up. La orden que habia quedado en DECISION la maestra la ejecuta en el tick 0 de
  la ronda nueva, asi que el programa tambien la aplica a su cuenta nueva. Probado en simulacion
  (`tb/tb_rondas.sv`, `results/rondas/`) con 10 ms -> 1 ms, 1 ms -> 0,1 ms y 0,1 ms -> 0,1 ms: la
  ronda 2 coincide con la referencia partiendo de esa orden (PASS en las 4 pruebas: 10 ms -> 1 ms, 1 ms -> 0,1 ms, 0,1 ms -> 0,1 ms y boton apretado en la pausa).
- **Soft reset.** Cualquier boton deja DECISION en 0x00 y reinicia todo. Se revisa dentro del loop
  de polling, para que sirva apretandolo en la pausa entre rondas.
- Pendiente para el 19/11: preguntar si hay pausa o reset entre rondas (`docs/checklist_19nov.md`).

### 1.6 Resultados contra las referencias

`results/algoritmo/comparacion.md` (`python3 ref/reporte.py`):

| serie | patrimonio | ordenes | comisiones | perdida max | no operar | comprar y mantener (perdida max) |
|---|---:|---:|---:|---:|---:|---:|
| practica completa (20000) | 10056 | 22 | 110 | 5886 | 10000 | 6497 (7788) |
| practica, primeros 2000 (como el tb) | 7271 | 4 | 20 | 3727 | 10000 | 6695 (4620) |
| 10 segmentos de 2000 (promedio) | 10224 | - | - | - | 10000 | 9747 |

En los segmentos le gana a comprar y mantener en 7 de 10 y queda en +477 en promedio. En las
sinteticas se ve el trade-off: en las bajistas gana (+395 contra comprar y mantener con 20000 ticks)
y en las alcistas fuertes pierde (-4857: entra tarde y sale en las correcciones). En las laterales y
volatiles paga whipsaws (-2393 en `volatil` con 72 ordenes). La perdida maxima es menor que la de
comprar y mantener en 24 de las 26 filas de `comparacion.md` (las excepciones son dos segmentos de
la practica). Esa es la apuesta: como el puntaje se mide contra
comprar y mantener y contra los otros grupos, preferimos no hundirnos en una ronda bajista aunque
eso cueste parte de una ronda alcista.

![patrimonio](../results/algoritmo/patrimonio_practica.png)

## 2. Assembly y mediciones (sw/trade.s)

### 2.1 Estructura

```
init -> poll (STATUS bit0 y botones, 13 ciclos por vuelta)
     -> lw PRICE (limpia el flag) -> lw ciclos -> ronda nueva?
     -> aplicar la orden anterior a la copia de caja/acciones
     -> EMAs -> warm-up -> senal -> decidir -> sw DECISION (una vez por tick)
     -> display (precio en hex) y LEDs -> poll
```

DECISION se escribe exactamente una vez por tick, aunque no haya orden (0x00), porque si no la
maestra repite la anterior. La unica otra escritura es el soft reset. No hay decision provisional:
la que cuenta el tb es la del final del calculo.

### 2.2 Registros, memoria y punto fijo

| registro | uso | registro | uso |
|---|---|---|---|
| x1 | ra (subrutinas) | x8 | ultima DECISION escrita |
| x2 | base SPI 0x80010000 | x9 | p, precio actual |
| x3 | base perifericos 0x80000000 | x10 | P = p * 256 |
| x4 | A, EMA rapida Q8 | x11..x15 | temporales |
| x5 | B, EMA lenta Q8 | x6, x7 | caja y acciones (copia propia) |

Los datos van al final de la imagen, despues del codigo (en la final, codigo `0x000`-`0x30F` y datos
`0x310`-`0x343`, ver el mapa en el README). Como todo esta bajo 2 KB, se accede con `lw x, var(x0)`
sin registro base. Precios en Q8: P <= 255 * 256 = 65280, asi que A, B, d e incluso d * 2^12 caben
en 32 bits.

### 2.3 Lo que Espino no tiene

- **Shift a la izquierda:** `add x, x, x` (d*16, d*32, 8p, la tabla p << k).
- **p << 8:** `sw x0, tmp` + `sb p, tmp+1` + `lw`, 7 ciclos en vez de 16 con sumas.
- **x >> k** (lo mas caro sin shifter): `(x << (16-k))` con sumas, despues `sw` y `lh` de la mitad
  alta. `lh` extiende el signo, asi que da piso(x / 2^k), igual que un `srai`. Sirve porque |x| < 2^16.
  Para k = 4 son 12 sumas, para k = 7 son 9.
- **q * p** (al vender): sumas de la tabla p, 2p, ..., 32p segun los bits de q (q <= 63).
- **(caja - 5) / p** (al comprar menos de 63): division con resta de 6 pasos con la misma tabla.
- **Promedios:** no se calculan. La senal compara `d * 2^m` contra `B` en vez de `d / B` contra 2^-m.

### 2.4 Equivalencia con la referencia

`scripts/check_equiv.sh`: el tb oficial con la serie completa (R3, 20000 ticks) y la misma serie en
`ref/trade_ref.py`. Despues `diff` entre `decisiones.csv` y `decisiones_ref.csv` (mismo formato:
tick, precio, decision en hex, caja, acciones, patrimonio). Lo mismo con las 14 series sinteticas en
`tb/tb_perf.sv` con `+SERIE=`. Resultado: 0 diferencias en la practica completa (20000 ticks) y en las 14 sinteticas, todas con 4/4 (`results/equivalencia/resumen.txt`).
Las tres variantes de hardware toman las mismas decisiones que la referencia (`diff` vacio de `results/{sw,shift,ema}/dec_r3.csv` contra `results/decisiones_ref.csv`).

### 2.5 Mediciones por tick

`tb/tb_perf.sv` cuenta, entre `byte_done` y la primera escritura a DECISION (el mismo criterio que el
tb oficial), las instrucciones retiradas (commit de `u_core.u_id`) y los ciclos. Una fila por tick en
`results/<variante>/perf_r3.csv`. Serie de practica completa, 20000 ticks, periodo 100 us:

| variante | IC prom | ciclos prom | ciclos peor | CPI | us prom | us peor | margen contra R3 |
|---|---:|---:|---:|---:|---:|---:|---:|
| sw | 77,0 | 175,7 | 292 | 2,281 | 7,03 | 11,68 | 7,7x |
| shift (final) | 54,0 | 127,7 | 246 | 2,364 | 5,11 | 9,84 | 9,2x |
| ema | 50,0 | 119,7 | 240 | 2,393 | 4,79 | 9,60 | 9,4x |

CPI = ciclos totales / instrucciones totales en la ventana. Es algo mayor que 2 por los loads (3
ciclos), los saltos tomados (3) y los 13 ciclos promedio que pasan entre byte_done y que el polling lo ve (`results/variants.md`).
El peor caso aparece en los ticks en que se ejecuta una compra o venta y hay que actualizar la copia
de caja (tabla p << k mas division o multiplicacion). Contra los periodos: el peor caso de la final
(9,84 us) es el 0,1 % de R1 (10 ms), el 1 % de R2 (1 ms) y el 10 % de R3 (0,1 ms).

Presupuesto del tb: (T - 9,5 us) / 40 ns = 249762 (R1), 24762 (R2) y 2262 (R3) ciclos. El peor caso de
la final es 246 ciclos, 9,2 veces bajo R3. Lo que se hace despues de DECISION (display,
LEDs) toma como maximo 34 ciclos mas hasta volver al polling.

Tb oficial con la variante final (`results/tb_oficial/`):

| ronda | PERIODO_NS | NTICKS | checks | patrimonio | peor caso (ciclos / presupuesto) | decisiones contra ref |
|---|---:|---:|---|---:|---|---|
| R1 | 10000000 | 200 | 4/4 | 10058 | 189 / 249762 | 0 diferencias |
| R2 | 1000000 | 2000 | 4/4 | 7271 | 245 / 24762 | 0 diferencias |
| R3 (comando del enunciado) | 100000 | 2000 | 4/4 | 7271 | 246 / 2262 | 0 diferencias |
| R3 serie completa | 100000 | 20000 | 4/4 | 10056 | 246 / 2262 | 0 diferencias |

![histograma](../results/histograma_ciclos.png)

En la placa se mide con el contador de ciclos (0x0C) y el de instrucciones retiradas (0x10). Queda
pendiente medirlo el 19/11.

## 3. Co-diseno hardware/software

### 3.1 Profiling

`tb_perf` le carga cada ciclo a la instruccion que esta en ID (la burbuja de un salto se la carga al
salto) y `scripts/profile.py` los reparte en secciones usando las etiquetas de `trade.s`. Variante
solo software, ventana precio -> DECISION, 20000 ticks (`results/profiling.md`):

| seccion | ciclos en la ventana | % | por tick |
|---|---:|---:|---:|
| polling (desde byte_done hasta que lo ve) | 259921 | 7,4 | 13,0 |
| leer precio y contador de ciclos | 120000 | 3,4 | 6,0 |
| deteccion de ronda nueva | 679989 | 19,3 | 34,0 |
| contabilidad (aplicar la orden anterior) | 61335 + 682 | 1,8 | 3,1 |
| **EMAs (kernel)** | **1460003** | **41,5** | **73,0** |
| warm-up y senal | 598288 | 17,0 | 29,9 |
| decidir + sw DECISION | 333938 | 9,5 | 16,7 |
| total | 3514156 | 100 | 175,7 |

El kernel dominante son las dos EMAs: f = 1460003 / 3514156 = 0,415 de la ventana. La mayor parte se va en emular el `>>`
con 21 sumas, mas `sw` y `lh`. Le sigue la contabilidad, que solo aparece en los ticks en que se
ejecuta una orden y que es la que define el peor caso (tabla p << k mas division o multiplicacion).

### 3.2 Alternativas implementadas

Cada una tiene su tb unitario self-checking (`scripts/run_unit_tbs.sh`, `results/unit/`):

- **(a) Shifter.** El barrel shifter completo de 32 bits (`Shifter=1`) suma 394 LCs sobre la version
  sw y **no cabe** (1453 LCs). Como el kernel solo usa `>> 4` y `>> 7`, hicimos uno barato
  (`Shifter=2`): un solo shifter a la derecha de 3 niveles (0..7 bits) para SRL/SRA. `slli` sigue
  siendo ADD. Cuesta 125 LCs y cabe (1184). Con el, la EMA es `sub`, `srai` y `add`.
  `tb/tb_alu_shift.sv` prueba los tres modos contra el operador de Verilog (480016 pruebas, 0
  errores). Ese tb encontro un bug: en el modo completo, un ternario mezclaba signed con unsigned y
  el SRA quedaba logico.
- **(c) Instruccion custom-0 `emaK rd, rs1, rs2` = rs1 + ((rs2 - rs1) >>> K).** Hace la EMA completa
  en una instruccion. La version de 32 bits con K de 0..15 suma 251 LCs y **no cabe** (1310). La
  de 20 bits con K de 0..7 (`EmaInsn=2`, `rtl/espino_core/espino_ema.v`) cuesta 127 LCs y cabe (1186).
  Es exacta si los operandos caben en 19 bits con signo, y las EMAs Q8 de precios de 8 bits son
  menores que 2^16. `tb/tb_ema.sv` (72304 pruebas, 0 errores) y `tb/tb_isa.sv` la prueban dentro del
  core.
- **Recorte del PC a 11 bits.** No es una variante, pero sin esto no cabia nada: el PC de 32 bits
  (registros, `pc + 4` y el sumador de destino de saltos) no hace falta con 2 KB de RAM. Pasar a 11
  bits libero 156 LCs (1215 -> 1059, `results/costos.md`). Esta en todas las variantes.
- **Contadores de medicion** (`results/costos.md`): `instret` de 16 bits cuesta 7 LCs (1052 -> 1059;
  de 32 bits serian 31) y el registro de peor latencia de 16 bits cuesta 126 (1059 -> 1185). Todo lo
  agregado al periferico y al SoC con el PC de 32 bits (contador de ciclos de 32 bits, lectura de 32
  bits, sincronizador de botones, segundo POR) suma 138 LCs sobre el base (1077 -> 1215). El registro
  de latencia quedo apagado en la final (`PerfLatW=0`), porque no cabe junto con el shifter
  (1184 + 126 > 1280).
- **No hicimos:** multiplicador (q * p solo aparece cuando se ejecuta una orden, ~1 % de los ticks,
  y un 8x8 en LUTs no cabe junto con nada mas), RF en flip-flops (2 x 16 x 32 bits de mux de lectura
  con 200 LCs libres no entra) ni PLL. Con PLL podriamos subir a ~40 MHz (Fmax medido 42-45 MHz),
  pero el presupuesto de ciclos no es el problema (ver 3.4).

### 3.3 Comparacion de variantes

`results/variants.md` (`scripts/build_variant.sh` + `scripts/sim_variant.sh` + `scripts/collect.py`):

| variante | SB_LUT4 | LCs (de 1280) | BRAM | Fmax MHz | 25 MHz | ciclos prom | ciclos peor | CPI | ciclos kernel/tick | Ops/s kernel |
|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
| repo base sin cambios | 908 | 1077 | 12 | 45,24 | PASS | - | - | - | - | - |
| sw | 897 | 1059 | 12 | 45,18 | PASS | 175,7 | 292 | 2,281 | 73,0 | 2,06 M |
| **shift (final)** | 1016 | 1184 | 12 | 44,95 | PASS | 127,7 | 246 | 2,364 | 25,0 | 6,00 M |
| ema | 1022 | 1186 | 12 | 42,58 | PASS | 119,7 | 240 | 2,393 | 17,0 | 8,82 M |
| shift_full | 1288 | 1453 | 12 | - | no cabe | - | - | - | - | - |
| ema_full | 1149 | 1310 | 12 | - | no cabe | - | - | - | - | - |

"ciclos kernel/tick" incluye armar P = p << 8 y leer `n` (lo que hay entre las etiquetas `ema:` y
`warm:`). Fmax varia +-2 MHz entre corridas de nextpnr con cambios chicos; todas cierran a 25 MHz.

**Ops/s.** Definimos operacion util como una operacion aritmetica del kernel de EMAs: por tick son 6
(resta, shift y suma de cada EMA). Ops/s del kernel = 6 * 25 MHz / ciclos del kernel por tick.

**Amdahl.** Con f = fraccion del kernel en la version sw y s = speedup del kernel medido, el
speedup predicho es 1/((1-f)+f/s):

| variante | s del kernel | speedup predicho | speedup medido (promedio) | speedup medido (peor caso) |
|---|---:|---:|---:|---:|
| shift | 73,0 / 25,0 = 2,92 | 1,376 | 1,376 | 292 / 246 = 1,187 |
| ema | 73,0 / 17,0 = 4,29 | 1,468 | 1,468 | 292 / 240 = 1,217 |

En el promedio, lo predicho coincide con lo medido: las variantes solo cambian el kernel y el resto
del programa toma los mismos ciclos. El limite con s infinito es 1/(1-f) = 1,711. En el peor caso
el speedup es menor, porque ese tick lo domina la contabilidad, que no acelera ninguna variante.
Despues de acelerar las EMAs, lo que mas pesa es la deteccion de ronda (34 ciclos por tick) y la
senal (30). Esos serian los siguientes candidatos, por ejemplo con un periferico que mida el periodo
o con shifts a la izquierda en hardware.

**Roofline** (`results/roofline.png`). Techo de computo: con CPI 2, una instruccion que hace una
operacion util da 0,5 op/ciclo; `emaK` hace 3 en 2 ciclos, 1,5 op/ciclo. Techo de memoria: 4 B por
`lw` de 3 ciclos = 1,33 B/ciclo. Intensidad aritmetica del kernel: ops utiles / bytes del puerto de
datos (los `sw/sb/lw/lh` del kernel, contados en el listado). Resultado (`results/variants.csv`): sw 0,24 op/B y 0,082 op/ciclo; shift 0,46 op/B y 0,240
op/ciclo; ema 0,46 op/B y 0,353 op/ciclo. Las tres estan bajo el techo de memoria con su
intensidad, pero lejos de el. El limite real es la sobrecarga de instrucciones: en sw, el kernel
gasta 21 sumas, mas `sw` y `lh`, para hacer 2 shifts. Las variantes suben la intensidad
(ya no hace falta el `sw`/`lh` del truco del shift) y acercan el kernel a los techos.

![roofline](../results/roofline.png)

**Calidad de la prediccion.** No cambia: las tres variantes toman exactamente las mismas decisiones
(misma aritmetica, `diff` vacio contra la referencia). El hardware nuevo solo cambia los ciclos.

### 3.4 Variante final: `shift`

- **Plata.** Ninguna variante gana mas, porque deciden lo mismo. Todas cumplen el deadline de R3
  con margen, asi que no hay ticks perdidos que una variante mas rapida pueda recuperar.
- **Rapidez.** `ema` es un poco mas rapida en el kernel (17 contra 25
  ciclos por tick), pero despues de acelerar el kernel lo que queda es el resto del tick, y la
  diferencia en el tick completo es de 8 en promedio (127,7 contra 119,7) y 6 en el peor caso (246 contra 240) ciclos.
- **Balance.** `shift` cuesta lo mismo que `ema` en area (1184 contra 1186 LCs) y tiene mejor Fmax
  (44,95 contra 42,58 MHz). Ademas es de proposito general: cualquier `srai/srli` del programa lo
  aprovecha, no solo una EMA de 20 bits. Y usa la codificacion estandar de RV32, que verificamos bit
  a bit contra GNU as. Frente a `sw` cuesta 125 LCs y nos da 1,19x de speedup en el peor
  caso y 1,38x en el promedio, o sea, mas margen si la maestra real tiene una transaccion
  SPI mas larga que los 9,5 us del tb.

Por eso la final es la que mejor balancea LUTs, ciclos y calidad (que es la misma en todas), y no la
mas rapida.

## 4. Verificacion

| que | como | resultado |
|---|---|---|
| tb oficial R1/R2/R3 | `scripts/run_tb_oficial.sh` | 4/4 en las 4 configuraciones (`results/tb_oficial/`) |
| equivalencia ref <-> asm | `scripts/check_equiv.sh` | 0 diferencias en la practica completa (20000 ticks) y en las 14 sinteticas, todas con 4/4 |
| assembler | `python3 -m unittest discover -s tests` (bit a bit contra GNU as 2.43.1) | 20/20 OK (`results/asm/tests_assembler.log`) |
| ema, shifter, perifericos, ISA en el core | `scripts/run_unit_tbs.sh` | PASS los 4 (`results/unit/`) |
| cambio de ronda y boton | `scripts/check_rondas.sh` | PASS en las 4 pruebas: 10 ms -> 1 ms, 1 ms -> 0,1 ms, 0,1 ms -> 0,1 ms y boton apretado en la pausa |
| POR | `results/por/` | tick 0 se lee con el POR separado |

## 5. Limitaciones y pendientes

- Falta todo lo de la placa: POR, primer tick, contadores MMIO y el boton (19/11).
- Si no hay pausa entre rondas, la deteccion automatica no la ve: hay que apretar el boton.
- R1 se corrio en el tb oficial con 200 ticks (a 10 ms por tick iverilog tarda horas).
- El algoritmo pierde contra comprar y mantener en series alcistas fuertes. Es el trade-off elegido (1.6).
