"""Simulador de la maestra, igual al task ejecutar() de tb/tb_proyecto_4.sv.

- DECISION parte en 0x00 (reset de tx_hold).
- En el tick n se ejecuta lo que estaba escrito en DECISION cuando bajo CS,
  o sea la respuesta a p(n-1), al precio p(n).
- Si el programa no escribe nada nuevo, se repite la decision anterior.
- Compra: q = min(q, (caja-5)//p), comision solo si q > 0.
- Venta: q = min(q, acciones), y ademas el tb pide caja + q*p >= 5.
"""
CAJA0 = 10000
COMISION = 5


def leer_serie(path, n=None):
    out = []
    with open(path) as f:
        f.readline()
        for line in f:
            line = line.strip()
            if line:
                out.append(int(line.split(",")[1]))
    return out[:n] if n else out


class Cuenta:
    def __init__(self):
        self.caja = CAJA0
        self.acciones = 0
        self.w = CAJA0
        self.peak = CAJA0
        self.max_dd = 0
        self.ordenes = 0

    def ejecutar(self, dec, p):
        q = dec & 0x3F
        acc = (dec >> 6) & 3
        if acc == 1:
            # en el tb la division es de int de SystemVerilog: trunca hacia 0
            lim = int((self.caja - COMISION) / p)
            if q > lim:
                q = lim
            if q > 0:
                self.caja -= q * p + COMISION
                self.acciones += q
                self.ordenes += 1
        elif acc == 2:
            if q > self.acciones:
                q = self.acciones
            if q > 0 and self.caja + q * p >= COMISION:
                self.caja += q * p - COMISION
                self.acciones -= q
                self.ordenes += 1
        self.w = self.caja + self.acciones * p
        if self.w > self.peak:
            self.peak = self.w
        if self.peak - self.w > self.max_dd:
            self.max_dd = self.peak - self.w


def simular(precios, agente, log=None, dec0=0):
    """agente(p) -> byte de decision (o None si no escribe nada ese tick).
    dec0: lo que hay en DECISION al empezar (0x00 despues del reset; en una ronda
    nueva sin reset de la placa queda la ultima decision de la ronda anterior)."""
    c = Cuenta()
    dec_reg = dec0
    for n, p in enumerate(precios):
        c.ejecutar(dec_reg, p)
        if log is not None:
            log.append((n, p, dec_reg, c.caja, c.acciones, c.w))
        d = agente(p)
        if d is not None:
            dec_reg = d & 0xFF
    return c


def comprar_y_mantener(precios):
    q = (CAJA0 - COMISION) // precios[0]
    return CAJA0 - COMISION - q * precios[0] + q * precios[-1]


def escribir_csv(path, log):
    with open(path, "w", newline="\n") as f:
        f.write("tick,precio,decision,caja,acciones,patrimonio\n")
        for n, p, d, caja, acc, w in log:
            f.write(f"{n},{p},{d:02x},{caja},{acc},{w}\n")
