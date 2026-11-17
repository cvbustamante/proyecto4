#!/usr/bin/env python3
"""Algoritmo de referencia de Pochoco Trader (Proyecto 4). Solo aritmetica entera,
paso a paso igual que sw/trade.s, para poder comparar decision por decision.

Idea: seguir la tendencia lenta y quedarse fuera en las bajadas.
  - Dos EMAs del precio en punto fijo Q8 (precio * 256):
        A += (P - A) >> 4    (rapida, ~16 ticks)
        B += (P - B) >> 7    (lenta, ~128 ticks)
    ">>" es shift aritmetico (piso), igual que en el asm.
  - Senal con histeresis relativa y asimetrica, sin dividir:
        d = A - B
        entra largo si  d * 32 >  B     (A sobre B en mas de 1/32 = 3,1 %)
        sale a plano si d * 16 < -B     (A bajo B en mas de 1/16 = 6,25 %)
  - Ordenes (llevamos copia propia de caja y acciones):
        largo: comprar 63 si caja - 5 >= 8 * p   (no pagar $5 por menos de 8 acciones)
        plano: vender 63 si acciones > 0
        si no: 0x00. Se escribe DECISION exactamente una vez por tick.
  - Warm-up: los primeros WARM ticks despues de un reset solo actualizan las EMAs.

Uso:
  python ref/trade_ref.py [serie.csv] [--n 20000] [--csv decisiones_ref.csv]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from maestra import CAJA0, COMISION, leer_serie, simular, comprar_y_mantener, escribir_csv

KF = 4        # EMA rapida
KS = 7        # EMA lenta
M_IN = 5      # umbral de entrada 2^-5
M_OUT = 4     # umbral de salida 2^-4
QMIN = 8
WARM = 16
COMPRA, VENTA, NADA = 0x7F, 0xBF, 0x00


class Trader:
    def __init__(self):
        self.reset()

    def reset(self):
        self.n = 0          # ticks desde el reset (satura en WARM)
        self.a = 0
        self.b = 0
        self.largo = 0
        self.caja = CAJA0
        self.acc = 0
        self.ult = NADA     # lo ultimo que escribimos en DECISION

    def aplicar(self, p):
        """La decision anterior se ejecuto al precio que acaba de llegar."""
        d = self.ult
        if d == COMPRA:
            disp = self.caja - COMISION
            q = 63 if disp >= 63 * p else disp // p     # disp >= 8p > 0 al comprar
            if q > 0:
                self.caja -= q * p + COMISION
                self.acc += q
        elif d == VENTA:
            q = self.acc if self.acc < 63 else 63
            if q > 0 and self.caja + q * p >= COMISION:     # igual que el tb
                self.caja += q * p - COMISION
                self.acc -= q

    def paso(self, p):
        self.aplicar(p)
        P = p << 8
        if self.n == 0:
            self.a = P
            self.b = P
        self.a += (P - self.a) >> KF
        self.b += (P - self.b) >> KS
        if self.n < WARM:
            self.n += 1
            dec = NADA
        else:
            d = self.a - self.b
            if (d << M_IN) > self.b:
                self.largo = 1
            elif (d << M_OUT) < -self.b:
                self.largo = 0
            if self.largo:
                dec = COMPRA if self.caja - COMISION >= QMIN * p else NADA
            else:
                dec = VENTA if self.acc > 0 else NADA
        self.ult = dec
        return dec


def correr(precios, log=None, dec0=0):
    """dec0: DECISION al empezar. Si no es 0 (ronda nueva sin reset de la placa), el
    programa la tiene como "ult" y la aplica a su cuenta nueva, igual que la maestra."""
    t = Trader()
    t.ult = dec0
    return simular(precios, t.paso, log, dec0)


def resumen(precios):
    c = correr(precios)
    return {
        "ticks": len(precios),
        "patrimonio": c.w,
        "ordenes": c.ordenes,
        "comisiones": COMISION * c.ordenes,
        "max_dd": c.max_dd,
        "no_operar": CAJA0,
        "comprar_y_mantener": comprar_y_mantener(precios),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("serie", nargs="?", default=os.path.join(os.path.dirname(__file__), "..", "tb", "practica.csv"))
    ap.add_argument("--n", type=int, default=None)
    ap.add_argument("--csv", default=None, help="escribe decisiones con el formato del tb")
    ap.add_argument("--off", type=int, default=0, help="empieza en este tick de la serie")
    ap.add_argument("--dec0", type=lambda x: int(x, 16), default=0, help="DECISION inicial en hex")
    a = ap.parse_args()
    pr = leer_serie(a.serie)[a.off:]
    if a.n:
        pr = pr[:a.n]
    log = []
    c = correr(pr, log, a.dec0)
    if a.csv:
        escribir_csv(a.csv, log)
    print(f"serie {a.serie}, {len(pr)} ticks")
    print(f"patrimonio final:   {c.w}")
    print(f"ordenes:            {c.ordenes}  (comisiones {COMISION * c.ordenes})")
    print(f"perdida maxima:     {c.max_dd}")
    print(f"no operar:          {CAJA0}")
    print(f"comprar y mantener: {comprar_y_mantener(pr)}")


if __name__ == "__main__":
    main()
