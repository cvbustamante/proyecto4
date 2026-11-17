#!/usr/bin/env python3
"""Analisis de practica.csv que usa el informe (seccion 1.1) y barrido de QMIN (1.4).

python ref/analisis_serie.py -> results/algoritmo/serie.md
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from maestra import leer_serie, simular, comprar_y_mantener
import trade_ref as T

RAIZ = os.path.join(os.path.dirname(__file__), "..")


def autocorr(x, k):
    m = sum(x) / len(x)
    d = [v - m for v in x]
    return sum(d[i] * d[i + k] for i in range(len(d) - k)) / sum(v * v for v in d)


def std(x):
    m = sum(x) / len(x)
    return math.sqrt(sum((v - m) ** 2 for v in x) / len(x))


def main():
    p = leer_serie(os.path.join(RAIZ, "tb", "practica.csv"))
    r = [p[i + 1] - p[i] for i in range(len(p) - 1)]
    out = ["# Analisis de practica.csv (ref/analisis_serie.py)", ""]
    out.append(f"- ticks {len(p)}, precio min {min(p)}, max {max(p)}, inicial {p[0]}, final {p[-1]}")
    out.append(f"- comprar y mantener: {comprar_y_mantener(p[:2000])} (2000 ticks), {comprar_y_mantener(p)} (20000 ticks); no operar 10000")
    out.append(f"- ticks sin cambio de precio: {100 * sum(1 for v in r if v == 0) / len(r):.1f} %")
    saltos = [(i + 1, v) for i, v in enumerate(r) if abs(v) >= 5]
    out.append(f"- saltos |dp| >= 5: {len(saltos)}: {saltos}")
    out.append("- autocorrelacion de dp: " + ", ".join(f"lag {k}: {autocorr(r, k):+.3f}" for k in (1, 2, 3, 5, 10)))
    lp = [math.log(v) for v in p]
    out.append("- std del log-retorno a k ticks / sqrt(k): " + ", ".join(
        f"k={k}: {std([lp[i + k] - lp[i] for i in range(len(lp) - k)]) / math.sqrt(k):.4f}" for k in (1, 10, 100, 1000)))
    out += ["", "## Retorno futuro con el lag de ejecucion", "",
            "Leemos p(n), la orden se ejecuta a p(n+1). Media de p(n+1+h) - p(n+1) segun el signo de los dos",
            "ultimos movimientos (dp(n), dp(n-1)). Unidades: precio.", "",
            "| (signo dp(n), signo dp(n-1)) | casos | h=1 | h=5 | h=20 | h=100 |", "|---|---:|---:|---:|---:|---:|"]
    sg = lambda v: (v > 0) - (v < 0)
    grupos = {}
    for n in range(2, len(p) - 102):
        grupos.setdefault((sg(p[n] - p[n - 1]), sg(p[n - 1] - p[n - 2])), []).append(n)
    maxabs1 = 0
    for k in sorted(grupos):
        ns = grupos[k]
        vals = [sum(p[n + 1 + h] - p[n + 1] for n in ns) / len(ns) for h in (1, 5, 20, 100)]
        maxabs1 = max(maxabs1, abs(vals[0]))
        out.append(f"| {k} | {len(ns)} | " + " | ".join(f"{v:+.3f}" for v in vals) + " |")
    out.append(f"\nMaximo |media| a h=1: {maxabs1:.3f} unidades de precio por tick.")

    out += ["", "## Sensibilidad a QMIN (algoritmo final, practica completa)", "",
            "| QMIN | patrimonio | ordenes |", "|---:|---:|---:|"]
    q0 = T.QMIN
    for q in (1, 4, 8, 16, 32):
        T.QMIN = q
        c = T.correr(p)
        out.append(f"| {q} | {c.w} | {c.ordenes} |")
    T.QMIN = q0
    txt = "\n".join(out) + "\n"
    open(os.path.join(RAIZ, "results", "algoritmo", "serie.md"), "w", newline="\n").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
