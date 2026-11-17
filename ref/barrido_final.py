"""Barrido de la familia final (tendencia) en practica + sinteticas.

python ref/barrido_final.py -> results/algoritmo/barrido_final.csv
Columnas *_exc = promedio de (W - comprar y mantener). sint_exc pondera igual cada tipo
y cada largo (20000 y 2000 ticks). obj = (sint_exc + seg_exc) / 2, que es lo que
usamos para ordenar (la practica completa NO entra al objetivo, para no sobreajustar).
"""
import itertools
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))
import estrategias as E
from maestra import leer_serie, simular, comprar_y_mantener
from sinteticas import generar, TIPOS

RAIZ = os.path.join(os.path.dirname(__file__), "..")
PRAC = leer_serie(os.path.join(RAIZ, "tb", "practica.csv"))
SEGS = [PRAC[i:i + 2000] for i in range(0, 20000, 2000)]
SINT = [(t, generar(t, s + 100)) for t in TIPOS for s in range(10)]


def fila(args):
    fab = lambda: E.tendencia(*args)
    full = simular(PRAC, fab())
    seg = [simular(s, fab()).w - comprar_y_mantener(s) for s in SEGS]
    segw = [simular(s, fab()).w for s in SEGS]
    tipos = {}
    for t, pr in SINT:
        for L in (20000, 2000):
            x = pr[:L]
            tipos.setdefault(f"{t}_{L}", []).append(simular(x, fab()).w - comprar_y_mantener(x))
    tm = {k: sum(v) / len(v) for k, v in tipos.items()}
    sint = sum(tm.values()) / len(tm)
    segx = sum(seg) / len(seg)
    return [*args, full.w, full.ordenes, full.max_dd, round(sum(segw) / 10), round(segx), round(sint), round((sint + segx) / 2)] + [round(tm[k]) for k in sorted(tm)], sorted(tm)


if __name__ == "__main__":
    grid = [(f, s, mi, mo, il) for f in (3, 4, 5) for s in (7, 8, 9) for mi in (4, 5, 6) for mo in (3, 4, 5) for il in (False, True)]
    with Pool() as p:
        res = p.map(fila, grid)
    cols = ["f", "s", "m_in", "m_out", "ini_largo", "prac20k", "ordenes", "max_dd", "seg_med", "seg_exc", "sint_exc", "obj"] + res[0][1]
    path = os.path.join(RAIZ, "results", "algoritmo", "barrido_final.csv")
    with open(path, "w", newline="\n") as fh:
        fh.write(",".join(cols) + "\n")
        for r, _ in res:
            fh.write(",".join(str(int(x)) if isinstance(x, bool) else str(x) for x in r) + "\n")
    print(",".join(cols[:12]))
    for r, _ in sorted(res, key=lambda x: -x[0][11])[:20]:
        print(r[:12])
