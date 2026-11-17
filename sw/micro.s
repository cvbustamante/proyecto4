# micro.s: generado por scripts/gen_micro.py, no editar a mano.
# Mide los ciclos de cada tipo de instruccion con el contador de ciclos (0x8000000C).
    li   x3, 0x80000000
    li   x6, 3
    li   x7, 5
# prueba 0: vacio
    lw   x1, 12(x3)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+0(x0)
# prueba 1: add
    lw   x1, 12(x3)
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    add x5, x6, x7
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+4(x0)
# prueba 2: addi
    lw   x1, 12(x3)
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    addi x5, x6, 1
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+8(x0)
# prueba 3: lui
    lw   x1, 12(x3)
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lui x5, 0x12345
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+12(x0)
# prueba 4: lw RAM
    lw   x1, 12(x3)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw x5, dato(x0)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+16(x0)
# prueba 5: lh RAM
    lw   x1, 12(x3)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lh x5, dato+2(x0)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+20(x0)
# prueba 6: lw MMIO
    lw   x1, 12(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw x5, 8(x3)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+24(x0)
# prueba 7: sw RAM
    lw   x1, 12(x3)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    sw x6, dato(x0)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+28(x0)
# prueba 8: sb RAM
    lw   x1, 12(x3)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    sb x6, dato+1(x0)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+32(x0)
# prueba 9: beq no tomado
    li x6, 1
    li x7, 2
    lw   x1, 12(x3)
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    beq x6, x7, fin
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+36(x0)
# prueba 10: beq tomado
    lw   x1, 12(x3)
    beq  x0, x0, t10_0
t10_0:
    beq  x0, x0, t10_1
t10_1:
    beq  x0, x0, t10_2
t10_2:
    beq  x0, x0, t10_3
t10_3:
    beq  x0, x0, t10_4
t10_4:
    beq  x0, x0, t10_5
t10_5:
    beq  x0, x0, t10_6
t10_6:
    beq  x0, x0, t10_7
t10_7:
    beq  x0, x0, t10_8
t10_8:
    beq  x0, x0, t10_9
t10_9:
    beq  x0, x0, t10_10
t10_10:
    beq  x0, x0, t10_11
t10_11:
    beq  x0, x0, t10_12
t10_12:
    beq  x0, x0, t10_13
t10_13:
    beq  x0, x0, t10_14
t10_14:
    beq  x0, x0, t10_15
t10_15:
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+40(x0)
# prueba 11: jal
    lw   x1, 12(x3)
    jal  x0, t11_0
t11_0:
    jal  x0, t11_1
t11_1:
    jal  x0, t11_2
t11_2:
    jal  x0, t11_3
t11_3:
    jal  x0, t11_4
t11_4:
    jal  x0, t11_5
t11_5:
    jal  x0, t11_6
t11_6:
    jal  x0, t11_7
t11_7:
    jal  x0, t11_8
t11_8:
    jal  x0, t11_9
t11_9:
    jal  x0, t11_10
t11_10:
    jal  x0, t11_11
t11_11:
    jal  x0, t11_12
t11_12:
    jal  x0, t11_13
t11_13:
    jal  x0, t11_14
t11_14:
    jal  x0, t11_15
t11_15:
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+44(x0)
# prueba 12: jalr
    la   x8, j12_0
    lw   x1, 12(x3)
    jalr x0, 0(x8)
j12_0:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_1:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_2:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_3:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_4:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_5:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_6:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_7:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_8:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_9:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_10:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_11:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_12:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_13:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_14:
    addi x8, x8, 8
    jalr x0, 0(x8)
j12_15:
    addi x8, x8, 8
# (cada jalr va con un addi de 2 ciclos, se resta en el tb)
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+48(x0)
# prueba 13: srai (variante shift)
    lw   x1, 12(x3)
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    srai x5, x6, 4
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+52(x0)
# prueba 14: ema4 (variante ema)
    lw   x1, 12(x3)
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    ema4 x5, x5, x6
    lw   x2, 12(x3)
    sub  x2, x2, x1
    sw   x2, res+56(x0)
    li   x1, 1
    sw   x1, listo(x0)
fin:
    j    fin
    .align 2
listo: .word 0
dato:  .word 0x12345678
res:   .space 60
