#!/bin/bash
# Tabla de costo por tipo de instruccion (seccion 3 del informe) -> results/micro.md
cd "$(dirname "$0")/.."
mkdir -p build results
python3 scripts/gen_micro.py >/dev/null
python3 tools/pochoasm.py sw/micro.s -o build/micro.hex --symbols build/micro.sym >/dev/null
L=$((16#$(awk '$2=="listo"{print substr($1,3)}' build/micro.sym) / 4))
R=$((16#$(awk '$2=="res"{print substr($1,3)}' build/micro.sym) / 4))
N=$(wc -l < build/micro_nombres.txt)
iverilog -g2012 -s tb_micro -o build/tb_micro $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_micro.sv 2>/dev/null
vvp -n build/tb_micro +LISTO=$L +RES=$R +N=$N | grep -E "^[0-9]+," > build/micro_raw.csv
python3 - <<'PY'
nombres = [l.strip() for l in open("build/micro_nombres.txt")]
raw = [int(l.split(",")[1]) for l in open("build/micro_raw.csv")]
base = raw[0]
out = ["# Costo por instruccion medido (sw/micro.s, 16 copias por bloque, contador de ciclos MMIO)", "",
       f"Overhead de medir (dos lw seguidos del contador): {base} ciclos", "",
       "| instruccion | ciclos del bloque | ciclos por instruccion |", "|---|---:|---:|"]
for n, r in zip(nombres[1:], raw[1:]):
    c = (r - base) / 16
    if n == "jalr":
        c -= 2          # cada jalr va con un addi de 2 ciclos
    out.append(f"| {n} | {r} | {c:.2f} |")
open("results/micro.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))
PY
