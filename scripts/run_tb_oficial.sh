#!/bin/bash
# Corre el tb oficial (tb/tb_proyecto_4.sv) con la variante por defecto (= final).
# uso: scripts/run_tb_oficial.sh <etiqueta> <PERIODO_NS> <NTICKS>
#   ej: scripts/run_tb_oficial.sh r1 10000000 200
# El tb oficial no se toca: se copia a build/oficial_<etq>/ cambiando solo los localparam
# PERIODO_NS y NTICKS (lo que el enunciado permite) y se corre ahi, para que cada corrida
# tenga su propio decisiones.csv. Con "default" corre los comandos exactos del enunciado
# desde la raiz (R3, 2000 ticks). Sin argumentos corre las 4 del informe.
set -e
cd "$(dirname "$0")/.."
if [ $# -eq 0 ]; then
  "$0" default
  "$0" r1 10000000 200
  "$0" r2 1000000 2000
  "$0" r3_20k 100000 20000
  exit 0
fi
etq=$1; per=$2; n=$3
if [ "$etq" != "default" ] && { [ -z "$per" ] || [ -z "$n" ]; }; then
  echo "uso: $0 [default | <etiqueta> <PERIODO_NS> <NTICKS>]" >&2
  exit 1
fi
mkdir -p results/tb_oficial
python3 tools/pochoasm.py sw/trade.s -o sw/trade.hex
if [ "$etq" = "default" ]; then
  iverilog -g2012 -s tb_proyecto_4 -o /tmp/tb_p4 $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_proyecto_4.sv
  vvp -n /tmp/tb_p4 | grep -v "finish called" | tee results/tb_oficial/default.log
  cp decisiones.csv results/tb_oficial/decisiones_default.csv
  exit 0
fi
d=build/oficial_$etq
mkdir -p $d
ln -sfn "$PWD/sw" $d/sw
ln -sfn "$PWD/tb" $d/tb
sed -e "s/localparam int    PERIODO_NS = [0-9]*;/localparam int    PERIODO_NS = $per;/" \
    -e "s/localparam int    NTICKS     = [0-9]*;/localparam int    NTICKS     = $n;/" \
    tb/tb_proyecto_4.sv > $d/tb_proyecto_4.sv
grep -E "localparam int +(PERIODO_NS|NTICKS)" $d/tb_proyecto_4.sv
iverilog -g2012 -s tb_proyecto_4 -o $d/tb_p4 $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v $d/tb_proyecto_4.sv
( cd $d && vvp -n tb_p4 ) | grep -v "finish called" | tee results/tb_oficial/$etq.log
cp $d/decisiones.csv results/tb_oficial/decisiones_$etq.csv
