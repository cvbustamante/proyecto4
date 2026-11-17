"""Series sinteticas para validar fuera de la serie de practica.

Modelo: log-precio con paseo aleatorio (sigma por tick), deriva por tramos,
saltos ocasionales, redondeo a entero y recorte a 1..255. Con sigma = 0.0052
y sin deriva se parece a practica.csv (medido: std del log-retorno a 100 y
1000 ticks / sqrt(k) da 0.0051 y 0.0054).

Uso: python ref/sinteticas.py  -> escribe tb/sint/<nombre>.csv
"""
import math
import os
import random

N = 20000

TIPOS = {
    # nombre: (deriva por tick, sigma, prob salto, tamano salto)
    "alcista": (+0.00006, 0.0052, 0.0, 0.0),
    "bajista": (-0.00006, 0.0052, 0.0, 0.0),
    "lateral": (0.0, 0.0052, 0.0, 0.0),
    "saltos": (0.0, 0.0040, 0.002, 0.05),
    "volatil": (0.0, 0.0090, 0.0, 0.0),
    "tranquila": (0.0, 0.0025, 0.0, 0.0),
    "regimenes": (None, 0.0052, 0.0005, 0.04),   # deriva cambia cada ~2000 ticks
}


def generar(tipo, semilla, n=N, p0=None):
    rnd = random.Random(f"{tipo}-{semilla}")
    mu, sig, pj, tj = TIPOS[tipo]
    x = math.log(p0 if p0 else rnd.uniform(60, 190))
    out = []
    deriva = mu if mu is not None else 0.0
    for t in range(n):
        if mu is None and t % 2000 == 0:
            deriva = rnd.choice([-1, 0, 1]) * rnd.uniform(0.00005, 0.00015)
        x += deriva + rnd.gauss(0, sig)
        if pj and rnd.random() < pj:
            x += rnd.choice([-1, 1]) * tj
        # que no se salga del rango 1..255 (rebota suave)
        x = min(max(x, math.log(8)), math.log(250))
        out.append(min(255, max(1, int(round(math.exp(x))))))
    return out


def escribir(path, precios):
    with open(path, "w", newline="\n") as f:
        f.write("tick,price\n")
        for i, p in enumerate(precios):
            f.write(f"{i},{p}\n")


def todas(semillas=range(5)):
    """Lista de (nombre, precios)."""
    return [(f"{t}_{s}", generar(t, s)) for t in TIPOS for s in semillas]


if __name__ == "__main__":
    d = os.path.join(os.path.dirname(__file__), "..", "tb", "sint")
    os.makedirs(d, exist_ok=True)
    for nombre, pr in todas(range(2)):
        escribir(os.path.join(d, nombre + ".csv"), pr)
        print(nombre, pr[0], min(pr), max(pr), pr[-1])
