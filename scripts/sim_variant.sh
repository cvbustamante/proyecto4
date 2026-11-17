#!/bin/bash
# Corre tb/tb_perf.sv con una variante.
# uso: scripts/sim_variant.sh <variante> [serie.csv] [periodo_ns] [nticks] [etiqueta]
# deja en results/<variante>/: perf_<etq>.csv (IC, ciclos, CPI, us por tick),
# prof_<etq>.csv (ciclos por PC), dec_<etq>.csv (formato del tb) y sim_<etq>.log
set -e
cd "$(dirname "$0")/.."
. scripts/variantes.sh
v=$1; serie=${2:-tb/practica.csv}; per=${3:-100000}; n=${4:-20000}; etq=${5:-r3}
variante "$v"
mkdir -p build/$v results/$v
python3 tools/pochoasm.py sw/trade.s -o build/$v/trade.hex --listing build/$v/trade.lst --symbols build/$v/trade.sym $ASM >/dev/null
poll=$(awk '$2=="poll"{print substr($1,3)}' build/$v/trade.sym)
exe=build/$v/perf_$etq.vvp
iverilog -g2012 -s tb_perf -Ptb_perf.PROGRAMA=\"build/$v/trade.hex\" $SIM -o $exe \
  $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_perf.sv
vvp -n $exe +SERIE=$serie +PERIODO=$per +NTICKS=$n +POLL=$poll \
  +DEC=results/$v/dec_$etq.csv +PERF=results/$v/perf_$etq.csv +PROF=results/$v/prof_$etq.csv \
  | grep -v "finish called" | tee results/$v/sim_$etq.log
