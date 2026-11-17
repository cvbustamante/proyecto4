#!/bin/bash
# Costo en LCs de cada cosa que le agregamos al SoC base (seccion 4.1 del informe).
# Sintetiza + PnR varias configuraciones con sw/echo.hex y arma results/costos.md.
cd "$(dirname "$0")/.."
mkdir -p results
cfgs=(
  "pc32_c32_r16:-set Shifter 0 -set PcW 32 -set PerfCycW 32 -set PerfRetW 16 -set PerfLatW 0"
  "pc11_c32_r0:-set Shifter 0 -set PcW 11 -set PerfCycW 32 -set PerfRetW 0 -set PerfLatW 0"
  "pc11_c32_r16:-set Shifter 0 -set PcW 11 -set PerfCycW 32 -set PerfRetW 16 -set PerfLatW 0"
  "pc11_c32_r32:-set Shifter 0 -set PcW 11 -set PerfCycW 32 -set PerfRetW 32 -set PerfLatW 0"
  "pc11_c32_r16_l16:-set Shifter 0 -set PcW 11 -set PerfCycW 32 -set PerfRetW 16 -set PerfLatW 16"
)
for c in "${cfgs[@]}"; do bash scripts/lc_cost.sh "${c%%:*}" sw/echo.hex "${c#*:}" > build/cost_${c%%:*}.txt & done
wait
{
  echo "# Costo de cada bloque agregado (scripts/costos.sh, sw/echo.hex, nextpnr --freq 25)"
  echo
  echo "Base: repo pochoco_soc sin cambios = $(grep -m1 ICESTORM_LC: results/base_ref/nextpnr.log | awk '{print $3}' | tr -d /) LCs (results/base_ref/)."
  echo
  echo "| configuracion | SB_LUT4 | LCs | BRAM | Fmax MHz |"
  echo "|---|---:|---:|---:|---:|"
  for c in "${cfgs[@]}"; do IFS=, read n lut lc ram f < build/cost_${c%%:*}.txt; echo "| $n | $lut | $lc | $ram | $f |"; done
  echo
  echo "pcW = ancho del PC, c = bits del contador de ciclos, r = bits de instret, l = bits del registro de peor latencia."
} | tee results/costos.md
