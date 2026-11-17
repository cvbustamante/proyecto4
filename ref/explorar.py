"""Barrido de estrategias candidatas con el simulador exacto.

python ref/explorar.py  -> results/algoritmo/barrido.csv

Para cada configuracion reporta:
  prac20k   patrimonio en practica.csv completa (20000 ticks)
  seg_med   promedio de patrimonio en los 10 segmentos de 2000 ticks
  seg_exc   promedio de (W - comprar y mantener) en esos segmentos
  sin_med   promedio de patrimonio en las sinteticas (20000 ticks)
  sin_exc   promedio de (W - comprar y mantener) en las sinteticas
  sin_min   peor patrimonio en las sinteticas
  ordenes   ordenes en practica completa
"""
import csv
import itertools
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))
import estrategias as E
from maestra import leer_serie, simular, comprar_y_mantener
from sinteticas import todas

RAIZ = os.path.join(os.path.dirname(__file__), "..")
PRAC = leer_serie(os.path.join(RAIZ, "tb", "practica.csv"))
SEGS = [PRAC[i:i + 2000] for i in range(0, 20000, 2000)]
SINT = todas(range(5))


def configs():
    for f, s, h in itertools.product([2, 3, 4, 5, 6, 7], [6, 7, 8, 9, 10, 11, 12], [0, 64, 128, 256, 512, 1024]):
        if s > f + 1:
            yield ("ema_cruce", (f, s, h))
    for s, h in itertools.product([5, 6, 7, 8, 9, 10, 11], [128, 256, 512, 1024, 2048]):
        yield ("precio_vs_ema", (s, h))
    for s, L, h in itertools.product([4, 6, 8], [64, 128, 256, 512], [0, 256, 512, 1024]):
        yield ("pendiente_ema", (s, L, h))
    for f, s, g, h in itertools.product([5, 6, 7], [8, 9, 10], [6, 7, 8], [0, 64, 128]):
        if s > f:
            yield ("macd", (f, s, g, h))
    for L in [5, 6, 7, 8, 9, 10, 11, 12]:
        yield ("ruptura", (L,))


def evaluar(cfg):
    nombre, args = cfg
    fab = getattr(E, nombre)
    c = simular(PRAC, fab(*args))
    seg = [simular(s, fab(*args)).w for s in SEGS]
    segx = [w - comprar_y_mantener(s) for w, s in zip(seg, SEGS)]
    sw, sx = [], []
    for _, pr in SINT:
        w = simular(pr, fab(*args)).w
        sw.append(w)
        sx.append(w - comprar_y_mantener(pr))
    return {
        "estrategia": nombre, "params": " ".join(map(str, args)),
        "prac20k": c.w, "ordenes": c.ordenes, "max_dd": c.max_dd,
        "seg_med": round(sum(seg) / len(seg)), "seg_exc": round(sum(segx) / len(segx)),
        "seg_min": min(seg),
        "sin_med": round(sum(sw) / len(sw)), "sin_exc": round(sum(sx) / len(sx)),
        "sin_min": min(sw),
    }


if __name__ == "__main__":
    out = os.path.join(RAIZ, "results", "algoritmo")
    os.makedirs(out, exist_ok=True)
    cfgs = list(configs())
    with Pool() as pool:
        filas = pool.map(evaluar, cfgs, chunksize=4)
    with open(os.path.join(out, "barrido.csv"), "w", newline="\n") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    base = [("siempre_plano", E.siempre(False)), ("siempre_largo", E.siempre(True))]
    for k in ("prac20k", "seg_med", "sin_med", "sin_exc"):
        print("top por", k)
        for r in sorted(filas, key=lambda r: -r[k])[:8]:
            print("  ", r)
    print(len(filas), "configuraciones")
