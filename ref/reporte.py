#!/usr/bin/env python3
"""Tablas y figuras del algoritmo para el informe.

python ref/reporte.py -> results/algoritmo/comparacion.md, comparacion.csv,
                         patrimonio_practica.png, sensibilidad.png

Para cada serie compara nuestro algoritmo con las dos referencias del enunciado:
  - no operar: 10000 siempre
  - comprar y mantener: compra (caja-5)/p0 en el tick 0 y no hace nada mas
    (igual que ref_w del tb oficial; la perdida maxima se calcula con su curva)
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(__file__))
from maestra import CAJA0, COMISION, leer_serie, comprar_y_mantener
from sinteticas import generar, TIPOS
import trade_ref as T

RAIZ = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(RAIZ, "results", "algoritmo")


def bh_curva(pr):
    q = (CAJA0 - COMISION) // pr[0]
    caja = CAJA0 - COMISION - q * pr[0]
    w = [caja + q * p for p in pr]
    peak, dd = CAJA0, 0
    for x in w:
        peak = max(peak, x)
        dd = max(dd, peak - x)
    return w, dd


def fila(nombre, pr):
    log = []
    c = T.correr(pr, log)
    bh, bh_dd = bh_curva(pr)
    return {"serie": nombre, "ticks": len(pr), "p0": pr[0], "pfin": pr[-1],
            "patrimonio": c.w, "ordenes": c.ordenes, "comisiones": COMISION * c.ordenes, "max_dd": c.max_dd,
            "no_operar": CAJA0, "cym": comprar_y_mantener(pr), "cym_ordenes": 1, "cym_max_dd": bh_dd,
            "vs_cym": c.w - comprar_y_mantener(pr), "vs_no_operar": c.w - CAJA0}, log


def main():
    os.makedirs(OUT, exist_ok=True)
    prac = leer_serie(os.path.join(RAIZ, "tb", "practica.csv"))
    filas = []
    f, log_full = fila("practica (20000)", prac)
    filas.append(f)
    filas.append(fila("practica (primeros 2000, como el tb)", prac[:2000])[0])
    for i in range(0, 20000, 2000):
        filas.append(fila(f"practica [{i}, {i + 2000})", prac[i:i + 2000])[0])
    sint = []
    for t in TIPOS:
        for s in range(10):
            pr = generar(t, s + 100)
            sint.append((t, fila(f"{t}_{s}", pr)[0], fila(f"{t}_{s} (2000)", pr[:2000])[0]))
    # promedio por tipo
    for t in TIPOS:
        for L, idx in ((20000, 1), (2000, 2)):
            rs = [x[idx] for x in sint if x[0] == t]
            prom = {k: round(sum(r[k] for r in rs) / len(rs)) for k in ("patrimonio", "ordenes", "comisiones", "max_dd", "cym", "cym_max_dd", "vs_cym", "vs_no_operar")}
            filas.append({"serie": f"sintetica {t}, {L} ticks (prom. 10)", "ticks": L, "p0": "-", "pfin": "-",
                          "no_operar": CAJA0, "cym_ordenes": 1, **prom})
    cols = ["serie", "ticks", "p0", "pfin", "patrimonio", "ordenes", "comisiones", "max_dd", "no_operar", "cym", "cym_max_dd", "vs_cym", "vs_no_operar"]
    with open(os.path.join(OUT, "comparacion.csv"), "w", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    md = ["# Algoritmo vs referencias (ref/reporte.py)", "",
          f"Parametros: EMA rapida 2^-{T.KF}, lenta 2^-{T.KS}, entrada 2^-{T.M_IN}, salida 2^-{T.M_OUT}, QMIN {T.QMIN}, warm-up {T.WARM}.", "",
          "| serie | p0 | p final | patrimonio | ordenes | comisiones | perdida max | no operar | comprar y mantener | perdida max CyM | vs CyM | vs no operar |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in filas:
        md.append(f"| {r['serie']} | {r['p0']} | {r['pfin']} | {r['patrimonio']} | {r['ordenes']} | {r['comisiones']} | {r['max_dd']} | "
                  f"{r['no_operar']} | {r['cym']} | {r['cym_max_dd']} | {r['vs_cym']:+} | {r['vs_no_operar']:+} |")
    segs = [r for r in filas if r["serie"].startswith("practica [")]
    gana = sum(1 for r in segs if r["vs_cym"] > 0)
    md += ["", f"Segmentos de 2000 de la practica: le gana a comprar y mantener en {gana} de {len(segs)}, "
               f"promedio vs CyM {sum(r['vs_cym'] for r in segs) / len(segs):+.0f}, promedio vs no operar "
               f"{sum(r['vs_no_operar'] for r in segs) / len(segs):+.0f}."]
    open(os.path.join(OUT, "comparacion.md"), "w", newline="\n").write("\n".join(md) + "\n")
    print("\n".join(md))

    # walk-forward de la familia final: elegir con una mitad y validar con la otra
    import estrategias as E
    from maestra import simular
    A, B = prac[:10000], prac[10000:]
    grid = [(f_, s_, mi, mo, False) for f_ in (3, 4, 5) for s_ in (7, 8, 9) for mi in (4, 5, 6) for mo in (3, 4, 5)]
    res = {g: (simular(A, E.tendencia(*g)).w, simular(B, E.tendencia(*g)).w) for g in grid}
    elegida = (T.KF, T.KS, T.M_IN, T.M_OUT, False)
    bestA = max(grid, key=lambda g: res[g][0])
    bestB = max(grid, key=lambda g: res[g][1])
    wf = ["", "## Walk-forward de la familia final (81 configuraciones, partiendo plano)", "",
          f"Mitades: A = ticks 0-9999 (comprar y mantener {comprar_y_mantener(A)}), B = ticks 10000-19999 (comprar y mantener {comprar_y_mantener(B)}).", "",
          "| configuracion (f, s, m_in, m_out) | W en A | W en B |", "|---|---:|---:|",
          f"| mejor en A: {bestA[:4]} | {res[bestA][0]} | {res[bestA][1]} (validacion) |",
          f"| mejor en B: {bestB[:4]} | {res[bestB][0]} (validacion) | {res[bestB][1]} |",
          f"| la elegida: {elegida[:4]} | {res[elegida][0]} | {res[elegida][1]} |",
          f"| mediana de las 81 | {sorted(r[0] for r in res.values())[40]} | {sorted(r[1] for r in res.values())[40]} |"]
    md += wf
    open(os.path.join(OUT, "comparacion.md"), "w", newline="\n").write("\n".join(md) + "\n")
    print("\n".join(wf))

    # curva de patrimonio en la practica
    bh, _ = bh_curva(prac)
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(9, 6), sharex=True, gridspec_kw={"height_ratios": [1, 1.3]})
    a1.plot(prac, color="#555", lw=0.6)
    largo = [1 if r[4] > 0 else 0 for r in log_full]
    ymin, ymax = min(prac), max(prac)
    a1.fill_between(range(len(prac)), ymin, ymax, where=largo, color="#2471a3", alpha=0.15, step="mid", label="con acciones")
    a1.set_ylabel("precio")
    a1.legend(loc="upper right", fontsize=8)
    a1.set_title("practica.csv: precio y periodos con acciones")
    a2.plot([r[5] for r in log_full], color="#2471a3", lw=1, label=f"algoritmo ({log_full[-1][5]})")
    a2.plot(bh, color="#c0392b", lw=1, label=f"comprar y mantener ({bh[-1]})")
    a2.axhline(CAJA0, color="k", lw=0.8, ls="--", label="no operar (10000)")
    a2.set_ylabel("patrimonio")
    a2.set_xlabel("tick")
    a2.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "patrimonio_practica.png"), dpi=130)

    # sensibilidad: obj alrededor del punto elegido (de barrido_final.csv)
    path = os.path.join(OUT, "barrido_final.csv")
    if os.path.exists(path):
        rows = [r for r in csv.DictReader(open(path)) if r["ini_largo"] == "0"]
        fig, axs = plt.subplots(1, 3, figsize=(12, 3.8))
        for ax, (f_, s_) in zip(axs, ((3, 7), (4, 7), (4, 8))):
            grid = [[None] * 3 for _ in range(3)]
            for r in rows:
                if int(r["f"]) == f_ and int(r["s"]) == s_:
                    grid[int(r["m_in"]) - 4][int(r["m_out"]) - 3] = int(r["seg_exc"])
            im = ax.imshow(grid, cmap="RdYlGn", vmin=-600, vmax=900, origin="lower")
            for i in range(3):
                for j in range(3):
                    ax.text(j, i, grid[i][j], ha="center", va="center", fontsize=9)
            ax.set_xticks(range(3), ["3", "4", "5"])
            ax.set_yticks(range(3), ["4", "5", "6"])
            ax.set_xlabel("m_out (salida 2^-m)")
            ax.set_ylabel("m_in (entrada 2^-m)")
            marca = " (elegida: 5,4)" if (f_, s_) == (T.KF, T.KS) else ""
            ax.set_title(f"EMAs 2^-{f_} / 2^-{s_}{marca}", fontsize=9)
        fig.suptitle("Promedio de (W - comprar y mantener) en los 10 segmentos de 2000 de la practica", fontsize=10)
        fig.colorbar(im, ax=axs, shrink=0.8)
        fig.savefig(os.path.join(OUT, "sensibilidad.png"), dpi=130, bbox_inches="tight")


if __name__ == "__main__":
    main()
