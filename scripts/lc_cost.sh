#!/bin/bash
# Sintetiza + PnR una configuracion y saca LCs, BRAM y Fmax. Para medir el costo de un bloque.
# uso: scripts/lc_cost.sh <nombre> <hex> "<chparams>"
set -e
n=$1; hex=$2; cp=$3
d=build/cost/$n; mkdir -p $d
yosys -q -p "read_verilog rtl/*.v rtl/espino_core/*.v; chparam -set MemFile \"$hex\" $cp pochoco_soc; synth_ice40 -top pochoco_soc -json $d/soc.json; tee -q -o $d/stat.txt stat"
nextpnr-ice40 --hx1k --package vq100 --freq 25 --json $d/soc.json --pcf goboard.pcf --asc $d/soc.asc -l $d/pnr.log >/dev/null 2>&1 || true
lut=$(grep -m1 "SB_LUT4" $d/stat.txt | awk '{print $1}')
lc=$(grep "ICESTORM_LC:" $d/pnr.log | tail -1 | awk '{print $3}' | cut -d/ -f1)
ram=$(grep "ICESTORM_RAM:" $d/pnr.log | tail -1 | awk '{print $3}' | cut -d/ -f1)
fmax=$(grep "Max frequency" $d/pnr.log | tail -1 | awk '{print $7}')
echo "$n,$lut,$lc,$ram,$fmax"
