#!/bin/bash
# Corre los testbenches unitarios self-checking y deja el log en results/unit/
cd "$(dirname "$0")/.."
mkdir -p build results/unit
iverilog -g2012 -s tb_ema -o build/tb_ema rtl/espino_core/espino_ema.v tb/tb_ema.sv && vvp -n build/tb_ema | grep -v finish | tee results/unit/tb_ema.log
iverilog -g2012 -s tb_alu_shift -o build/tb_alu rtl/espino_core/espino_alu.v tb/tb_alu_shift.sv && vvp -n build/tb_alu | grep -v finish | tee results/unit/tb_alu_shift.log
iverilog -g2012 -s tb_periph -o build/tb_periph rtl/pochoco_periph.v tb/tb_periph.sv && vvp -n build/tb_periph | grep -v finish | tee results/unit/tb_periph.log
# prueba de sistema: srai/srli/emaK/auipc/jal dentro del SoC
python3 tools/pochoasm.py sw/test_isa.s -o build/test_isa.hex --symbols build/test_isa.sym --listing build/test_isa.lst >/dev/null
L=$((16#$(awk '$2=="listo"{print substr($1,3)}' build/test_isa.sym) / 4))
R=$((16#$(awk '$2=="res"{print substr($1,3)}' build/test_isa.sym) / 4))
A=$(grep "auipc x5" build/test_isa.lst | awk '{print $1}')
J=$(grep "jal x6" build/test_isa.lst | awk '{print $1}')
iverilog -g2012 -s tb_isa -o build/tb_isa $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_isa.sv 2>/dev/null \
  && vvp -n build/tb_isa +LISTO=$L +RES=$R +AUIPC=$A +JAL=$J | grep -v finish | tee results/unit/tb_isa.log
