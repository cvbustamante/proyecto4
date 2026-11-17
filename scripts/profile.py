#!/usr/bin/env python3
"""Profiling por secciones de trade.s y ley de Amdahl.

Lee, para cada variante, results/<v>/prof_r3.csv (ciclos por PC que saca tb_perf) y
build/<v>/trade.sym (direccion de cada etiqueta), y reparte los ciclos en secciones.
Usa solo la "ventana" precio -> DECISION (lo que mide el deadline) y tambien el total.

python3 scripts/profile.py  -> results/profiling.md y results/profiling.csv
"""
import csv
import os
import sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VARIANTES = ["sw", "shift", "ema"]

# seccion: (etiqueta inicio, etiqueta fin). Rango [inicio, fin).
SECCIONES = [
    ("polling", "poll", "leer"),
    ("leer precio y ciclos", "leer", "ronda"),
    ("ronda nueva", "ronda", "aplicar"),
    ("contabilidad (aplicar orden)", "aplicar", "ema"),
    ("EMAs (kernel)", "ema", "warm"),
    ("warm-up y senal", "warm", "decidir"),
    ("decidir + sw DECISION", "decidir", "mostrar"),
    ("display, LEDs, boton", "mostrar", "hacer_tab"),
    ("tabla p<<k (contabilidad)", "hacer_tab", "reset_duro"),
    ("reset", "reset_duro", "datos"),
]


def simbolos(v):
    s = {}
    for line in open(os.path.join(RAIZ, "build", v, "trade.sym")):
        a, n = line.split()
        s[n] = int(a, 16)
    return s


def perfil(v, etq="r3"):
    sym = simbolos(v)
    filas = list(csv.DictReader(open(os.path.join(RAIZ, "results", v, f"prof_{etq}.csv"))))
    sec = {nombre: [0, 0, 0] for nombre, _, _ in SECCIONES}
    for f in filas:
        pc = int(f["pc"], 16)
        for nombre, a, b in SECCIONES:
            if sym[a] <= pc < sym[b]:
                sec[nombre][0] += int(f["ciclos_total"])
                sec[nombre][1] += int(f["ciclos_ventana"])
                sec[nombre][2] += int(f["retiradas"])
                break
    # la tabla p<<k se llama desde la contabilidad, en la ventana cuenta como contabilidad
    return sec


def ticks(v, etq="r3"):
    filas = list(csv.DictReader(open(os.path.join(RAIZ, "results", v, f"perf_{etq}.csv"))))
    return [(int(f["ic"]), int(f["ciclos"])) for f in filas]


def main():
    etq = sys.argv[1] if len(sys.argv) > 1 else "r3"
    out_md = []
    out_csv = [["variante", "seccion", "ciclos_ventana", "frac_ventana", "ciclos_total", "frac_total", "retiradas"]]
    datos = {}
    for v in VARIANTES:
        if not os.path.exists(os.path.join(RAIZ, "results", v, f"prof_{etq}.csv")):
            print("falta", v, file=sys.stderr)
            continue
        sec = perfil(v, etq)
        tw = sum(x[1] for x in sec.values())
        tt = sum(x[0] for x in sec.values())
        t = ticks(v, etq)
        datos[v] = {"sec": sec, "tw": tw, "n": len(t),
                    "cic_med": sum(c for _, c in t) / len(t), "cic_max": max(c for _, c in t),
                    "ic_med": sum(i for i, _ in t) / len(t)}
        out_md.append(f"\n### Variante `{v}` ({len(t)} ticks, ventana precio -> DECISION)\n")
        out_md.append("| seccion | ciclos en ventana | % ventana | ciclos totales | % total | instr. retiradas |")
        out_md.append("|---|---:|---:|---:|---:|---:|")
        for nombre, _, _ in SECCIONES:
            c_t, c_w, r = sec[nombre]
            out_md.append(f"| {nombre} | {c_w} | {100 * c_w / tw:.1f} | {c_t} | {100 * c_t / tt:.1f} | {r} |")
            out_csv.append([v, nombre, c_w, f"{c_w / tw:.4f}", c_t, f"{c_t / tt:.4f}", r])
        out_md.append(f"| **total** | {tw} | 100 | {tt} | 100 | |")

    if "sw" in datos:
        sw = datos["sw"]
        k = "EMAs (kernel)"
        f = sw["sec"][k][1] / sw["tw"]
        out_md.append("\n### Amdahl (base: variante `sw`, kernel = EMAs, caso promedio por tick)\n")
        out_md.append(f"Fraccion del kernel en la ventana: f = {sw['sec'][k][1]} / {sw['tw']} = {f:.3f}\n")
        out_md.append("| variante | ciclos kernel por tick | s del kernel | speedup predicho 1/((1-f)+f/s) | ciclos promedio por tick | speedup medido (prom.) | peor caso | speedup medido (peor) |")
        out_md.append("|---|---:|---:|---:|---:|---:|---:|---:|")
        for v, d in datos.items():
            kc = d["sec"][k][1] / d["n"]
            s = (sw["sec"][k][1] / sw["n"]) / kc
            pred = 1 / ((1 - f) + f / s)
            med = sw["cic_med"] / d["cic_med"]
            peor = sw["cic_max"] / d["cic_max"]
            out_md.append(f"| {v} | {kc:.1f} | {s:.2f} | {pred:.3f} | {d['cic_med']:.1f} | {med:.3f} | {d['cic_max']} | {peor:.3f} |")
            out_csv.append([v, "amdahl", f"kernel={kc:.2f}", f"s={s:.3f}", f"pred={pred:.4f}", f"med={med:.4f}", f"peor={peor:.4f}"])
        out_md.append(f"\nLimite de Amdahl con s -> infinito: {1 / (1 - f):.3f}")
    txt = "# Profiling de trade.s (tb_perf, practica.csv, 20000 ticks, R3)\n" + "\n".join(out_md) + "\n"
    open(os.path.join(RAIZ, "results", "profiling.md"), "w", newline="\n").write(txt)
    with open(os.path.join(RAIZ, "results", "profiling.csv"), "w", newline="\n") as fh:
        csv.writer(fh, lineterminator="\n").writerows(out_csv)
    print(txt)


if __name__ == "__main__":
    main()
