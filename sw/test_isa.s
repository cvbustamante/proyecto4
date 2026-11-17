# test_isa.s: programa de prueba para tb/tb_isa.sv. Ejecuta las instrucciones de las
# variantes (srai/srli del shifter barato y emaK) y deja los resultados en res[].
# El tb compara contra su propio modelo.
    li   x1, -70000
    li   x2, 65280
    li   x3, 12345
    srai x4, x1, 0
    sw   x4, res+0(x0)
    srai x4, x1, 1
    sw   x4, res+4(x0)
    srai x4, x1, 2
    sw   x4, res+8(x0)
    srai x4, x1, 3
    sw   x4, res+12(x0)
    srai x4, x1, 4
    sw   x4, res+16(x0)
    srai x4, x1, 5
    sw   x4, res+20(x0)
    srai x4, x1, 6
    sw   x4, res+24(x0)
    srai x4, x1, 7
    sw   x4, res+28(x0)
    srli x4, x1, 3
    sw   x4, res+32(x0)
    srli x4, x2, 7
    sw   x4, res+36(x0)
    mv   x4, x3
    ema1 x4, x4, x2
    sw   x4, res+40(x0)
    mv   x4, x3
    ema4 x4, x4, x2
    sw   x4, res+44(x0)
    mv   x4, x3
    ema7 x4, x4, x2
    sw   x4, res+48(x0)
    mv   x4, x2
    ema4 x4, x4, x3
    sw   x4, res+52(x0)
    auipc x5, 0
    sw   x5, res+56(x0)
    jal  x6, sig
sig:
    sw   x6, res+60(x0)
    li   x7, 1
    sw   x7, listo(x0)
fin:
    j    fin
    .align 2
listo: .word 0
res:   .space 64
