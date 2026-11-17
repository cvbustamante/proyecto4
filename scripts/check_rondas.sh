#!/bin/bash
# Prueba de cambio de ronda (tb/tb_rondas.sv) con la variante por defecto.
# uso: scripts/check_rondas.sh <etq> <T1_ns> <GAP_ns> <T2_ns> <BTN 0|1>
# Ronda 1: practica desde el tick 4950, 40 ticks (termina con "comprar 63" en DECISION).
# Ronda 2: practica desde el tick 2600, 50 ticks (compra en los ticks 34-35).
# Compara la ronda 2 con ref/trade_ref.py partiendo de lo que quedo en DECISION
# (o 0x00 si se apreto el boton).
set -e
cd "$(dirname "$0")/.."
etq=$1; t1=$2; gap=$3; t2=$4; btn=$5
mkdir -p build results/rondas
python3 tools/pochoasm.py sw/trade.s -o sw/trade.hex > /dev/null
iverilog -g2012 -s tb_rondas -o build/tb_rondas_$etq $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_rondas.sv
vvp -n build/tb_rondas_$etq +OFF1=4950 +N1=40 +T1=$t1 +GAP=$gap +OFF2=2600 +N2=50 +T2=$t2 +BTN=$btn \
  +DEC=results/rondas/dec_$etq.csv | grep -v finish > results/rondas/$etq.log
python3 - "$etq" "$btn" <<'PY' | tee -a results/rondas/$etq.log
import csv, subprocess, sys
etq, btn = sys.argv[1], int(sys.argv[2])
rows = list(csv.DictReader(open(f"results/rondas/dec_{etq}.csv")))
r1 = [r for r in rows if r["ronda"] == "1"]
r2 = [r for r in rows if r["ronda"] == "2"]
dec0 = "00" if btn else r2[0]["decision"]
subprocess.run(["python3", "ref/trade_ref.py", "--off", "2600", "--n", "50", "--dec0", dec0,
                "--csv", f"build/ref_rondas_{etq}.csv"], check=True, capture_output=True)
ref = list(csv.DictReader(open(f"build/ref_rondas_{etq}.csv")))
dif = [(a["tick"], a["decision"], b["decision"]) for a, b in zip(r2, ref)
       if (a["decision"], a["caja"], a["acciones"]) != (b["decision"], b["caja"], b["acciones"])]
print(f"lo que quedo en DECISION al final de la ronda 1 y la maestra ejecuta en el tick 0 de la ronda 2: {r2[0]['decision']}")
print(f"ronda 2: {len(r2)} ticks, ordenes en ticks {[r['tick'] for r in r2 if r['decision'] != '00']}")
print(f"diferencias con ref (dec0={dec0}): {len(dif)} {dif[:5]}")
print("PASS rondas" if not dif else "FAIL rondas")
PY
