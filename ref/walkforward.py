"""Walk-forward y sensibilidad de las familias finalistas.

python ref/walkforward.py -> results/algoritmo/walkforward.txt y sensibilidad.csv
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
SINT = [(t, s, generar(t, s + 100)) for t in TIPOS for s in range(10)]   # semillas distintas al barrido

FAM = {
    "ema_cruce": [(f, s, h) for f in (3, 4, 5) for s in (7, 8, 9) for h in (512, 768, 1024, 1536)],
    "ema_cruce_rel": [(f, s, m) for f in (3, 4, 5) for s in (7, 8, 9) for m in (4, 5, 6)],
}


def w(fam, args, pr):
    return simular(pr, getattr(E, fam)(*args)).w


def fila(job):
    fam, args = job
    a, b = PRAC[:10000], PRAC[10000:]
    segs = [PRAC[i:i + 2000] for i in range(0, 20000, 2000)]
    r = {"fam": fam, "args": args,
         "A": w(fam, args, a), "B": w(fam, args, b), "full": w(fam, args, PRAC),
         "seg": sum(w(fam, args, s) - comprar_y_mantener(s) for s in segs) / len(segs)}
    por_tipo = {}
    for t, s, pr in SINT:
        por_tipo.setdefault(t, []).append(w(fam, args, pr) - comprar_y_mantener(pr))
        por_tipo.setdefault(t + "_2k", []).append(w(fam, args, pr[:2000]) - comprar_y_mantener(pr[:2000]))
    r["tipos"] = {k: sum(v) / len(v) for k, v in por_tipo.items()}
    r["sint"] = sum(r["tipos"].values()) / len(r["tipos"])
    return r


if __name__ == "__main__":
    jobs = [(f, a) for f, l in FAM.items() for a in l]
    with Pool() as p:
        res = p.map(fila, jobs)
    out = os.path.join(RAIZ, "results", "algoritmo")
    with open(os.path.join(out, "sensibilidad.csv"), "w", newline="\n") as f:
        tipos = sorted(res[0]["tipos"])
        f.write("familia,params,practica_A,practica_B,practica_20k,seg2k_exc,sint_exc," + ",".join(tipos) + "\n")
        for r in res:
            f.write(f"{r['fam']},{' '.join(map(str, r['args']))},{r['A']},{r['B']},{r['full']},{r['seg']:.0f},{r['sint']:.0f},"
                    + ",".join(f"{r['tipos'][t]:.0f}" for t in tipos) + "\n")
    lines = []
    for fam in FAM:
        rr = [r for r in res if r["fam"] == fam]
        bestA = max(rr, key=lambda r: r["A"])
        bestB = max(rr, key=lambda r: r["B"])
        lines.append(f"{fam}: elegido en mitad A (ticks 0-9999) = {bestA['args']} -> A={bestA['A']} | valida en B={bestA['B']}")
        lines.append(f"{fam}: elegido en mitad B (ticks 10000-19999) = {bestB['args']} -> B={bestB['B']} | valida en A={bestB['A']}")
        lines.append(f"{fam}: rango en B de todas las configs: {min(r['B'] for r in rr)}..{max(r['B'] for r in rr)}")
    bhA = comprar_y_mantener(PRAC[:10000]); bhB = comprar_y_mantener(PRAC[10000:])
    lines.append(f"referencias: comprar y mantener A={bhA} B={bhB}, no operar=10000")
    for r in sorted(res, key=lambda r: -(r["sint"] + r["seg"]))[:12]:
        lines.append(f"  {r['fam']} {r['args']}: full={r['full']} A={r['A']} B={r['B']} seg_exc={r['seg']:.0f} sint_exc={r['sint']:.0f}")
    txt = "\n".join(lines)
    open(os.path.join(out, "walkforward.txt"), "w", newline="\n").write(txt + "\n")
    print(txt)
