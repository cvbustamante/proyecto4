#!/usr/bin/env python3
"""Junta los resultados de todas las variantes en results/variants.csv y .md,
y hace los graficos (roofline, histograma de ciclos por tick).

Necesita (de scripts/build_variant.sh y scripts/sim_variant.sh):
  results/<v>/resumen.txt, results/<v>/perf_r3.csv, results/<v>/prof_r3.csv, build/<v>/trade.lst
y results/profiling.csv (scripts/profile.py).

Definiciones (las mismas del informe):
  - operacion util = una operacion aritmetica del kernel de EMAs: por tick son 6
    (resta, shift y suma para cada una de las 2 EMAs).
  - Ops/s del kernel = 6 * f / ciclos del kernel por tick
  - decisiones/s max = f / ciclos promedio por tick (si los ticks llegaran pegados)
  - roofline: techo de computo = ops utiles por ciclo si cada instruccion hiciera solo
    trabajo util (0.5 con CPI 2 de la ALU; 1.5 con ema, que hace 3 ops en 2 ciclos);
    techo de memoria = 4 B por lw de 3 ciclos = 1.33 B/ciclo; intensidad aritmetica =
    ops utiles / bytes que el kernel mueve por el puerto de datos.
"""
import csv
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = os.path.join(RAIZ, "results")
VARS = ["sw", "shift", "ema"]
SOLO_AREA = ["shift_full", "ema_full"]
OPS_TICK = 6
BYTES = {"lw": 4, "sw": 4, "lh": 2, "lhu": 2, "sh": 2, "lb": 1, "lbu": 1, "sb": 1}
DESC = {
    "base_ref": "repo base sin cambios (PC 32 bits, sin contadores)",
    "sw": "solo software (PC 11 bits + contadores)",
    "shift": "shifter barato: SRL/SRA 0..7 bits",
    "ema": "custom-0 emaK de 20 bits",
    "shift_full": "barrel shifter completo de 32 bits",
    "ema_full": "emaK de 32 bits, K 0..15",
}


def resumen(v):
    d = {}
    p = os.path.join(R, v, "resumen.txt")
    if not os.path.exists(p):
        return d
    for line in open(p):
        if "=" in line:
            k, _, val = line.strip().partition("=")
            d[k] = val
    return d


def base_ref():
    st = open(os.path.join(R, "base_ref", "yosys_stat.txt")).read()
    pl = open(os.path.join(R, "base_ref", "nextpnr.log")).read()
    lc = re.findall(r"ICESTORM_LC:\s+(\d+)/", pl)[-1]
    fm = re.findall(r"Max frequency for clock.*?: ([\d.]+) MHz \((PASS|FAIL)", pl)[-1]
    return {"sb_lut4": re.search(r"(\d+)\s+SB_LUT4", st).group(1), "icestorm_lc": lc,
            "bram": re.search(r"(\d+)\s+SB_RAM40_4K", st).group(1), "fmax_mhz": fm[0], "timing_25mhz": fm[1]}


def perf(v):
    f = os.path.join(R, v, "perf_r3.csv")
    if not os.path.exists(f):
        return None
    rows = [(int(r["ic"]), int(r["ciclos"])) for r in csv.DictReader(open(f))]
    ic = [a for a, _ in rows]
    cy = [b for _, b in rows]
    return {"n": len(rows), "ic_med": sum(ic) / len(ic), "ic_max": max(ic), "cic_med": sum(cy) / len(cy),
            "cic_max": max(cy), "cpi": sum(cy) / sum(ic), "ciclos": cy}


def bytes_kernel(v):
    """Bytes que mueve el kernel (de 'ema:' a 'warm:') por el puerto de datos, del listado."""
    lst = open(os.path.join(RAIZ, "build", v, "trade.lst")).read().splitlines()
    dentro, b, ops = False, 0, 0
    for l in lst:
        if l.startswith("ema:"):
            dentro = True
            continue
        if l.startswith("warm:"):
            break
        if dentro and re.match(r"^[0-9a-f]{4}  ", l):
            m = l.split()[2]
            b += BYTES.get(m, 0)
    return b


def amdahl():
    out = {}
    p = os.path.join(R, "profiling.csv")
    if not os.path.exists(p):
        return out
    for r in csv.reader(open(p)):
        if len(r) > 1 and r[1] == "amdahl":
            vals = dict(x.split("=") for x in r[2:])
            out[r[0]] = {k: float(x) for k, x in vals.items()}
    return out


def main():
    # copia con el nombre que usa el informe: results/perf_<variante>.csv
    for v in VARS:
        src = os.path.join(R, v, "perf_r3.csv")
        if os.path.exists(src):
            with open(src, "rb") as a, open(os.path.join(R, f"perf_{v}.csv"), "wb") as b:
                b.write(a.read())
    am = amdahl()
    filas = []
    br = base_ref()
    filas.append({"variante": "base_ref", **br})
    for v in VARS + SOLO_AREA:
        filas.append({"variante": v, **resumen(v)})
    for f in filas:
        v = f["variante"]
        f["descripcion"] = DESC.get(v, "")
        p = perf(v) if v in VARS else None
        if p:
            f.update({"ticks": p["n"], "ic_prom": f"{p['ic_med']:.1f}", "ic_peor": p["ic_max"],
                      "ciclos_prom": f"{p['cic_med']:.1f}", "ciclos_peor": p["cic_max"], "cpi": f"{p['cpi']:.3f}",
                      "us_prom": f"{p['cic_med'] * 0.04:.2f}", "us_peor": f"{p['cic_max'] * 0.04:.2f}",
                      "margen_r3": f"{2262 / p['cic_max']:.1f}x",
                      "decisiones_por_s": f"{25e6 / p['cic_med']:.0f}"})
            a = am.get(v)
            if a:
                kc = a["kernel"]
                f.update({"ciclos_kernel": f"{kc:.1f}", "s_kernel": f"{a['s']:.2f}",
                          "ops_s_kernel": f"{OPS_TICK * 25e6 / kc:.3e}",
                          "speedup_amdahl": f"{a['pred']:.3f}", "speedup_medido": f"{a['med']:.3f}",
                          "speedup_peor": f"{a['peor']:.3f}"})
            f["bytes_kernel"] = bytes_kernel(v)
    cols = ["variante", "descripcion", "sb_lut4", "icestorm_lc", "bram", "fmax_mhz", "timing_25mhz", "palabras_imagen",
            "ticks", "ic_prom", "ic_peor", "ciclos_prom", "ciclos_peor", "cpi", "us_prom", "us_peor", "margen_r3",
            "decisiones_por_s", "ciclos_kernel", "s_kernel", "ops_s_kernel", "bytes_kernel",
            "speedup_amdahl", "speedup_medido", "speedup_peor"]
    with open(os.path.join(R, "variants.csv"), "w", newline="\n") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
    md = ["# Variantes (generado por scripts/collect.py)", "",
          "Area y timing: yosys `stat` + nextpnr `--hx1k --package vq100 --freq 25`. "
          "Ciclos: tb/tb_perf.sv con practica.csv, 20000 ticks, periodo 100 us (R3), ventana byte_done -> DECISION.", "",
          "| variante | descripcion | SB_LUT4 | LCs (de 1280) | BRAM | Fmax MHz | 25 MHz | ciclos prom | ciclos peor | IC prom | CPI | us peor | margen R3 | ciclos kernel | Ops/s kernel | speedup Amdahl | speedup medido |",
          "|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for f in filas:
        g = lambda k: str(f.get(k, "-")) if f.get(k, "") != "" else "-"
        md.append(f"| {f['variante']} | {g('descripcion')} | {g('sb_lut4')} | {g('icestorm_lc')} | {g('bram')} | {g('fmax_mhz')} | "
                  f"{g('timing_25mhz')} | {g('ciclos_prom')} | {g('ciclos_peor')} | {g('ic_prom')} | {g('cpi')} | {g('us_peor')} | "
                  f"{g('margen_r3')} | {g('ciclos_kernel')} | {g('ops_s_kernel')} | {g('speedup_amdahl')} | {g('speedup_medido')} |")
    md += ["", "NO_PNR = no cabe en la HX1K (nextpnr no logra ubicar el diseno), solo se reporta el area de yosys.",
           "Ops/s del kernel = 6 operaciones utiles (resta, shift, suma de cada EMA) * 25 MHz / ciclos del kernel por tick."]
    open(os.path.join(R, "variants.md"), "w", newline="\n").write("\n".join(md) + "\n")
    print("\n".join(md))

    # roofline
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bw = 4 / 3
    xs = [0.02 * 1.15 ** i for i in range(60)]
    for techo, nombre, est in ((0.5, "techo de computo ALU (CPI 2): 0.5 op/ciclo", "-"),
                               (1.5, "techo con ema (3 ops en 2 ciclos): 1.5 op/ciclo", "--")):
        ax.plot(xs, [min(techo, bw * x) for x in xs], est, color="#444" if techo == 0.5 else "#888", label=nombre)
    colores = {"sw": "#c0392b", "shift": "#2471a3", "ema": "#1e8449"}
    for f in filas:
        v = f["variante"]
        if v in VARS and f.get("ciclos_kernel"):
            ai = OPS_TICK / f["bytes_kernel"]
            perf_ = OPS_TICK / float(f["ciclos_kernel"])
            ax.plot([ai], [perf_], "o", color=colores[v], markersize=8)
            ax.annotate(f"{v}\nAI={ai:.2f} op/B\n{perf_:.3f} op/ciclo", (ai, perf_), textcoords="offset points",
                        xytext={"ema": (8, 6), "shift": (8, -30), "sw": (8, -4)}[v], fontsize=8)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("intensidad aritmetica (ops utiles / byte del puerto de datos)")
    ax.set_ylabel("ops utiles / ciclo")
    ax.set_title("Roofline de Espino (kernel de EMAs, por tick)")
    ax.text(0.03, bw * 0.03 * 1.3, "memoria: 4 B / 3 ciclos = 1.33 B/ciclo", rotation=33, fontsize=8, color="#444")
    ax.legend(fontsize=8, loc="lower right")
    ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(R, "roofline.png"), dpi=130)

    # histograma de ciclos por tick
    fig, ax = plt.subplots(figsize=(7, 4))
    for v in VARS:
        p = perf(v)
        if p:
            ax.hist(p["ciclos"], bins=range(0, max(p["ciclos"]) + 10, 4), histtype="step", lw=1.5,
                    color=colores[v], label=f"{v}: prom {p['cic_med']:.0f}, peor {p['cic_max']}")
    ax.axvline(2262, color="k", ls="--", lw=1)
    ax.text(2262, ax.get_ylim()[1] * 0.5, " presupuesto R3\n 2262 ciclos", fontsize=8)
    ax.set_yscale("log")
    ax.set_xlabel("ciclos byte_done -> DECISION")
    ax.set_ylabel("ticks")
    ax.set_title("Ciclos por tick (practica.csv, 20000 ticks)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(R, "histograma_ciclos.png"), dpi=130)


if __name__ == "__main__":
    main()
