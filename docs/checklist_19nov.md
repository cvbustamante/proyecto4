# Checklist prueba de conexion con la FPGA maestra (19/11)

## Antes de ir

- [ ] Bitstreams listos en un pendrive o en el notebook:
  - `build/echo/pochoco_soc.bin` (prueba de protocolo):
    `make bin VARIANT=echo HEX=sw/echo.hex CHPARAM=""`
  - `build/final/pochoco_soc.bin` (version final): `scripts/build_variant.sh final`
- [ ] `iceprog` funcionando en el notebook que llevamos (en Windows con el driver de Zadig, o
      en WSL pasando el USB con `usbipd`). Probarlo en la casa con la Go Board.
- [ ] Cables dupont hembra-hembra para el PMOD, al menos 5 (SCLK, MOSI, CS_n, MISO, GND).

## Conexion

- [ ] Tierra comun entre la Go Board y la maestra (pin GND del PMOD).
- [ ] Las dos placas a 3,3 V. No conectar los 3,3 V entre placas, solo GND y senales.
- [ ] Pines PMOD (goboard.pcf): SCLK 62, MISO 63, MOSI 64, CS_n 65.
- [ ] MISO es solo nuestro (la maestra tiene una linea por grupo). SCLK, MOSI y CS_n son compartidos:
      no manejarlos nunca desde nuestra placa.

## Pruebas, en este orden

1. [ ] Programar `echo`. En el display tiene que aparecer el ultimo precio en hex y cambiar
       en cada tick. Si no cambia: revisar SCLK/CS_n/GND.
2. [ ] Con `echo`, la maestra tiene que recibir en el tick n el precio del tick n-1. Pedir ver
       lo que recibe (o su pantalla) y anotar 3 o 4 pares precio/respuesta.
3. [ ] Que se lea el primer tick: programar la placa ANTES de que la maestra parta y ver que la
       primera respuesta sea el primer precio (y no 0x00 dos veces). Esto confirma el POR
       (SPI con 16 ciclos, core con 256 ciclos, ver rtl/pochoco_soc.v).
4. [ ] Programar la version final. Mirar los LEDs: LED0 = objetivo largo, LED1 = tenemos acciones,
       LED2 = warm-up (los primeros 16 ticks), LED3 = mando una orden este tick.
5. [ ] Apretar un boton (soft reset) en medio de la serie: LED2 tiene que prenderse otra vez
       (warm-up) y no tiene que salir ninguna orden repetida.

## Preguntarle al profe (anotar las respuestas)

- [ ] Hay reset o pausa entre rondas? Cuanto dura la pausa? (nuestra deteccion de ronda nueva
      pide un hueco > 8 veces el periodo anterior; si no hay pausa no la vamos a ver y hay que
      apretar el boton entre rondas)
- [ ] Caja inicial y comision definitivas (asumimos 10000 y 5, igual que el tb).
- [ ] Las series de la competencia tienen 20000 ticks? (el tb usa 2000 por defecto)
- [ ] En el primer tick la maestra ejecuta lo que haya en DECISION, que despues del reset es 0x00?
- [ ] El periodo de cada ronda es exactamente 10 ms, 1 ms y 0,1 ms? Cuanto dura la transaccion SPI
      real (el tb usa 9,5 us con SCLK de 1 MHz)?
- [ ] Se puede dejar la placa programada entre rondas o hay que reprogramar?

## Si algo cambia

- Caja o comision distintas: cambiar `CAJA0`/`COMISION` en `sw/trade.s` (y en `ref/maestra.py`
  para la referencia), volver a correr `scripts/check_equiv.sh` y `scripts/build_variant.sh final`.
- Si no hay pausa entre rondas: el plan es apretar el boton entre rondas (deja DECISION en 0x00
  y reinicia la copia de caja y acciones).
