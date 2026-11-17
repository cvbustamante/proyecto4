# echo.s: prueba de protocolo con la maestra.
# Responde con el mismo byte que llego. Como la maestra lee DECISION al bajar CS,
# en el tick n tiene que recibir p(n-1). En decisiones.csv: decision(n) == precio(n-1).
# Ojo: la maestra igual ejecuta ese byte como orden (en la prueba da lo mismo).
# Muestra el precio en el display y en los LEDs el nibble bajo.

    .equ PER, 0x80000000
    .equ SPI, 0x80010000

    li   x1, PER
    li   x2, SPI
poll:
    lw   x3, 0(x2)          # STATUS
    andi x3, x3, 1          # bit0 = hay precio nuevo
    beqz x3, poll
    lw   x4, 4(x2)          # PRICE (limpia el flag)
    sw   x4, 8(x2)          # DECISION = precio
    sw   x4, 0(x1)          # display
    sw   x4, 4(x1)          # LEDs
    j    poll
