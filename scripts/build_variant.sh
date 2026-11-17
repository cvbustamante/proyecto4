#!/bin/bash
# Arma una variante completa: ensambla trade.s con sus -D, sintetiza con chparam,
# hace PnR a 25 MHz y deja el resumen en results/<variante>/resumen.txt
# uso: scripts/build_variant.sh <sw|shift|ema|final|shift_full|ema_full> [freq]
set -e
cd "$(dirname "$0")/.."
. scripts/variantes.sh
v=$1; f=${2:-25}
variante "$v"
mkdir -p build/$v results/$v
python3 tools/pochoasm.py sw/trade.s -o build/$v/trade.hex --listing build/$v/trade.lst --symbols build/$v/trade.sym $ASM
rm -f build/$v/pochoco_soc.json
make --no-print-directory bin VARIANT=$v HEX=build/$v/trade.hex CHPARAM="$HW" FREQ=$f || echo "PnR fallo (no cabe o no cierra timing)"
st=results/$v/yosys_stat.txt; pl=results/$v/nextpnr.log
lut=$(grep -m1 "SB_LUT4" $st | awk '{print $1}')
ram=$(grep -m1 "SB_RAM40_4K" $st | awk '{print $1}')
lc=$(grep "ICESTORM_LC:" $pl | tail -1 | awk '{print $3}' | tr -d /)
fmax=$(grep "Max frequency" $pl | tail -1 | sed 's/.*: \([0-9.]*\) MHz.*/\1/')
ok=$(grep "Max frequency" $pl | tail -1 | grep -o "PASS\|FAIL" || echo "NO_PNR")
{
  echo "variante=$v"
  echo "asm=$ASM"
  echo "chparam=$HW"
  echo "sb_lut4=$lut"
  echo "icestorm_lc=$lc"
  echo "bram=$ram"
  echo "fmax_mhz=$fmax"
  echo "timing_${f}mhz=$ok"
  echo "palabras_imagen=$(wc -l < build/$v/trade.hex)"
} | tee results/$v/resumen.txt
