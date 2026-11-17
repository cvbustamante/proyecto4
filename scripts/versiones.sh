#!/bin/bash
# Guarda las versiones de las herramientas en results/versiones.txt (para el README)
cd "$(dirname "$0")/.."
{
  echo "yosys:          $(yosys -V)"
  echo "nextpnr-ice40:  $(nextpnr-ice40 --version 2>&1 | head -1)"
  echo "icepack:        $(icepack -h 2>&1 | grep -m1 -i 'icestorm\|usage' ) (IceStorm de oss-cad-suite $(cat $(dirname $(which yosys))/../VERSION 2>/dev/null))"
  echo "iceprog:        $(iceprog --help 2>&1 | head -1) (mismo paquete)"
  echo "iverilog:       $(iverilog -V 2>&1 | head -1)"
  echo "python3:        $(python3 --version 2>&1)"
  echo "matplotlib:     $(python3 -c 'import matplotlib; print(matplotlib.__version__)' 2>/dev/null || echo 'no instalado en este python')"
  echo "GNU as (tests): $(riscv-none-elf-as --version 2>/dev/null | head -1 || echo 'no')"
} | tee results/versiones.txt
