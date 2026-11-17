# trade.s: Pochoco Trader para Espino (RV32E). Proyecto 4, Arquitectura de Computadores.
#
# Algoritmo (igual a ref/trade_ref.py, decision por decision):
#   A += (P - A) >> 4,  B += (P - B) >> 7      EMAs del precio en Q8 (P = p*256)
#   d = A - B
#   entra largo si d*32 > B, sale a plano si d*16 < -B   (3,1 % / 6,25 %)
#   largo: comprar 63 si caja-5 >= 8p ; plano: vender 63 si tenemos acciones ; si no 0x00
#   los primeros 16 ticks despues de un reset no opera (warm-up)
#
# Ciclo principal:
#   poll STATUS (y boton) -> lw PRICE -> lw ciclos (ronda nueva?) -> aplicar la orden
#   anterior a nuestra copia de caja/acciones -> EMAs -> senal -> decidir -> sw DECISION
#   -> display/LEDs -> poll
# DECISION se escribe exactamente una vez por tick (si no hay orden, 0x00), porque
# si no se escribe la maestra repite la anterior. La unica otra escritura es el soft
# reset del boton, que la deja en 0x00.
#
# Mapa de registros (RV32E: x0..x15, no hay mas)
#   x1  ra (subrutinas)            x9  p, precio actual (0..255)
#   x2  base SPI 0x80010000        x10 P = p*256 (Q8)
#   x3  base perifericos 0x8000_0  x11..x15 temporales
#   x4  A, EMA rapida (Q8)
#   x5  B, EMA lenta (Q8)
#   x6  caja (copia propia)
#   x7  acciones (copia propia)
#   x8  ult: lo ultimo que escribimos en DECISION
#
# Memoria de datos: al final de la imagen (ver etiquetas despues de "datos:"), todo
# bajo 2 KB, asi que se accede con "lw xN, var(x0)" sin registro base.
#
# Punto fijo: precios en Q8 (8 bits de fraccion). P <= 255*256 = 65280, asi que A, B,
# P-A y d caben de sobra en 32 bits aun multiplicados por 2^12.
#
# Sin shifter (variante sw):
#   x << k   : k veces "add x, x, x"
#   x >> k   : (x << (16-k)) y despues sw + lh de la mitad alta = piso de x / 2^k,
#              igual que un shift aritmetico. Sirve porque |x| < 2^16.
#   p << 8   : sb del precio en el byte 1 de una palabra en 0, y lw
#   q * p    : sumas de la tabla p, 2p, 4p, ... 64p segun los bits de q (q <= 63)
#   caja / p : division con resta, 6 pasos con la misma tabla (q < 63)
# Variantes de hardware (se eligen con -D, la tabla esta en scripts/variantes.sh):
#   USE_SHIFT=1 : usa srai (shifter barato de la ALU: solo a la derecha, 0..7 bits;
#                 los shifts a la izquierda siguen siendo sumas)
#   USE_EMA=1   : usa la instruccion custom-0 emaK rd, rs1, rs2 = rs1 + ((rs2-rs1) >>> K)

# variante final = shift. Para las otras: -D USE_SHIFT=0 (sw) o -D USE_SHIFT=0 -D USE_EMA=1 (ema)
    .equ USE_SHIFT, 1
    .equ USE_EMA, 0

    .equ PER, 0x80000000
    .equ SPI, 0x80010000
    .equ COMPRA, 0x7F          # 01 111111: comprar 63
    .equ VENTA, 0xBF           # 10 111111: vender 63
    .equ CAJA0, 10000
    .equ COMISION, 5
    .equ WARM, 16
    .equ KF, 4
    .equ KS, 7

inicio:
    li   x2, SPI
    li   x3, PER
    jal  x1, reset_duro

# espera precio nuevo y mira el boton: 13 ciclos por vuelta.
# El boton (soft reset) se revisa aca y no despues de cada tick, para que funcione
# apretandolo en la pausa entre rondas (ahi no llegan precios).
poll:
    lw   x11, 0(x2)            # STATUS
    andi x11, x11, 1           # bit0 = new_price
    bnez x11, leer
    lw   x11, 8(x3)            # botones
    beqz x11, poll
    sw   x0, 8(x2)             # soft reset: DECISION en 0 para no repetir la ultima orden
    jal  x1, reset_duro
    j    poll

leer:
    lw   x9, 4(x2)             # PRICE, al leerlo se limpia new_price
    lw   x11, 12(x3)           # contador de ciclos

# ronda nueva: si el hueco desde el tick anterior es > 8 veces el periodo anterior,
# la maestra reinicio caja y acciones, asi que reiniciamos todo menos ult (esa orden
# ya la ejecuto la maestra en la cuenta nueva, y la aplicamos abajo).
ronda:
    lw   x12, tlast(x0)
    sw   x11, tlast(x0)
    sub  x12, x11, x12         # x12 = ciclos desde el tick anterior
    lw   x13, lim(x0)
    bgeu x13, x12, r_ok
    jal  x1, reset_estado
r_ok:
    lw   x13, skip(x0)         # el primer tick despues de un reset no sirve para medir
    beqz x13, r_lim
    sw   x0, skip(x0)
    j    aplicar
r_lim:
    li   x13, 0x20000000       # si delta*8 no cabe en 32 bits, satura
    bgeu x12, x13, r_sat
    add  x12, x12, x12
    add  x12, x12, x12
    add  x12, x12, x12
    sw   x12, lim(x0)
    j    aplicar
r_sat:
    li   x12, -1
    sw   x12, lim(x0)

# la orden que escribimos en el tick anterior se ejecuto al precio que acaba de llegar.
# hacemos la misma cuenta que la maestra en nuestra copia
aplicar:
    beqz x8, ema               # caso comun: no habia orden
    li   x11, COMPRA
    beq  x8, x11, ap_compra
    li   x11, VENTA
    bne  x8, x11, ema

ap_venta:
    beqz x7, ema               # sin acciones: no pasa nada (y no cobra)
    mv   x14, x7               # q = min(acciones, 63)
    li   x13, 63
    bge  x13, x14, v_q
    mv   x14, x13
v_q:
    jal  x1, hacer_tab
    li   x15, 0                # x15 = q*p
    andi x11, x14, 1
    beqz x11, m2
    lw   x12, tab+0(x0)
    add  x15, x15, x12
m2:
    andi x11, x14, 2
    beqz x11, m4
    lw   x12, tab+4(x0)
    add  x15, x15, x12
m4:
    andi x11, x14, 4
    beqz x11, m8
    lw   x12, tab+8(x0)
    add  x15, x15, x12
m8:
    andi x11, x14, 8
    beqz x11, m16
    lw   x12, tab+12(x0)
    add  x15, x15, x12
m16:
    andi x11, x14, 16
    beqz x11, m32
    lw   x12, tab+16(x0)
    add  x15, x15, x12
m32:
    andi x11, x14, 32
    beqz x11, m_fin
    lw   x12, tab+20(x0)
    add  x15, x15, x12
m_fin:
    add  x15, x6, x15
    addi x15, x15, -COMISION   # caja + q*p - 5
    blt  x15, x0, ema          # el tb no deja la caja negativa (no pasa nunca con p >= 5)
    mv   x6, x15
    sub  x7, x7, x14
    j    ema

ap_compra:
    addi x13, x6, -COMISION    # disp = caja - 5
    blt  x13, x9, ema          # no alcanza ni para 1: q = 0, no cobra
    jal  x1, hacer_tab
    lw   x11, tab+24(x0)       # 64p
    sub  x11, x11, x9          # 63p
    blt  x13, x11, c_div
    sub  x6, x13, x11          # q = 63: caja = disp - 63p
    addi x7, x7, 63
    j    ema
c_div:
    # q = disp / p con q < 63, division con resta de 6 pasos. Lo que sobra es la caja
    # nueva: caja - q*p - 5 = disp - q*p = resto.
    li   x14, 0
    lw   x11, tab+20(x0)
    blt  x13, x11, c16
    sub  x13, x13, x11
    addi x14, x14, 32
c16:
    lw   x11, tab+16(x0)
    blt  x13, x11, c8
    sub  x13, x13, x11
    addi x14, x14, 16
c8:
    lw   x11, tab+12(x0)
    blt  x13, x11, c4
    sub  x13, x13, x11
    addi x14, x14, 8
c4:
    lw   x11, tab+8(x0)
    blt  x13, x11, c2
    sub  x13, x13, x11
    addi x14, x14, 4
c2:
    lw   x11, tab+4(x0)
    blt  x13, x11, c1
    sub  x13, x13, x11
    addi x14, x14, 2
c1:
    blt  x13, x9, c_fin
    sub  x13, x13, x9
    addi x14, x14, 1
c_fin:
    mv   x6, x13
    add  x7, x7, x14

# EMAs. Si n == 0 (recien reseteado) parten en el precio actual
ema:
    sw   x0, tmp(x0)           # P = p << 8 con un sb en el byte 1
    sb   x9, tmp+1(x0)
    lw   x10, tmp(x0)
    lw   x15, n(x0)
    bnez x15, ema_upd
    mv   x4, x10
    mv   x5, x10
ema_upd:
.if USE_EMA
    ema4 x4, x4, x10           # A += (P - A) >>> 4
    ema7 x5, x5, x10           # B += (P - B) >>> 7
.else
.if USE_SHIFT
    sub  x11, x10, x4
    srai x11, x11, KF
    add  x4, x4, x11
    sub  x11, x10, x5
    srai x11, x11, KS
    add  x5, x5, x11
.else
    sub  x11, x10, x4          # (P - A) << 12, despues >> 16 con lh
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    sw   x11, tmp(x0)
    lh   x11, tmp+2(x0)
    add  x4, x4, x11
    sub  x11, x10, x5          # (P - B) << 9, despues >> 16 con lh
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    sw   x11, tmp(x0)
    lh   x11, tmp+2(x0)
    add  x5, x5, x11
.endif
.endif

# warm-up: los primeros WARM ticks solo actualizan las EMAs
warm:
    li   x11, WARM
    bge  x15, x11, senal
    addi x15, x15, 1
    sw   x15, n(x0)
    li   x12, 0
    j    escribir

senal:
    sub  x11, x4, x5           # d = A - B
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11
    add  x11, x11, x11         # d*16
    add  x12, x11, x11         # d*32
    lw   x13, largo(x0)
    bge  x5, x12, s_salida     # d*32 > B ?
    li   x13, 1
    j    s_fin
s_salida:
    sub  x14, x0, x5
    bge  x11, x14, s_fin       # d*16 < -B ?
    li   x13, 0
s_fin:
    sw   x13, largo(x0)

decidir:
    beqz x13, d_plano
    add  x11, x9, x9
    add  x11, x11, x11
    add  x11, x11, x11         # 8p
    addi x14, x6, -COMISION
    li   x12, COMPRA
    bge  x14, x11, escribir    # alcanza para al menos 8 acciones
    li   x12, 0
    j    escribir
d_plano:
    li   x12, VENTA            # vender 63 (la maestra recorta a lo que tengamos)
    bnez x7, escribir
    li   x12, 0

escribir:
    sw   x12, 8(x2)            # DECISION, una vez por tick
    mv   x8, x12

# de aqui para abajo ya no apura (tiene que terminar antes del siguiente precio)
mostrar:
    sw   x9, 0(x3)             # display: ultimo precio en hex
    lw   x11, largo(x0)        # LEDs: 0 largo, 1 con acciones, 2 warm-up, 3 mando orden
    snez x12, x7
    add  x12, x12, x12
    or   x11, x11, x12
    lw   x12, n(x0)
    slti x12, x12, WARM
    add  x12, x12, x12
    add  x12, x12, x12
    or   x11, x11, x12
    beqz x8, led_ok
    ori  x11, x11, 8
led_ok:
    sw   x11, 4(x3)
    j    poll

# tabla p, 2p, 4p, ..., 64p en tab[0..6]
hacer_tab:
    mv   x11, x9
    sw   x11, tab+0(x0)
    add  x11, x11, x11
    sw   x11, tab+4(x0)
    add  x11, x11, x11
    sw   x11, tab+8(x0)
    add  x11, x11, x11
    sw   x11, tab+12(x0)
    add  x11, x11, x11
    sw   x11, tab+16(x0)
    add  x11, x11, x11
    sw   x11, tab+20(x0)
    add  x11, x11, x11
    sw   x11, tab+24(x0)
    ret

# reset_duro: encendido o boton. Ademas de reset_estado borra ult y la medicion del periodo
reset_duro:
    li   x8, 0
    li   x11, -1
    sw   x11, lim(x0)
    li   x11, 1
    sw   x11, skip(x0)
# reset_estado: ronda nueva (la maestra vuelve a caja inicial y 0 acciones)
reset_estado:
    li   x6, CAJA0
    li   x7, 0
    sw   x0, n(x0)
    sw   x0, largo(x0)
    ret

    .align 2
datos:
tmp:    .word 0
n:      .word 0                # ticks desde el reset, satura en WARM
largo:  .word 0                # 1 = objetivo largo
tlast:  .word 0                # ciclos del tick anterior
lim:    .word -1               # 8 * periodo anterior
skip:   .word 1
tab:    .space 28              # p << k, k = 0..6
