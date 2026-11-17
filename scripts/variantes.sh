# Tabla de variantes de co-diseno. La usan build_variant.sh, sim_variant.sh y check_equiv.sh.
#   ASM : -D para el assembler (que camino de trade.s se arma)
#   HW  : chparam de yosys sobre pochoco_soc
#   SIM : -P para tb_perf (los mismos parametros del SoC)
# La variante "final" es la que queda por defecto en el RTL y en trade.s.
variante() {
  case "$1" in
    sw)    ASM="-D USE_SHIFT=0 -D USE_EMA=0"; HW="-set Shifter 0 -set EmaInsn 0"; SIM="-Ptb_perf.SHIFTER=0 -Ptb_perf.EMAINSN=0" ;;
    shift) ASM="-D USE_SHIFT=1 -D USE_EMA=0"; HW="-set Shifter 2 -set EmaInsn 0"; SIM="-Ptb_perf.SHIFTER=2 -Ptb_perf.EMAINSN=0" ;;
    ema)   ASM="-D USE_SHIFT=0 -D USE_EMA=1"; HW="-set Shifter 0 -set EmaInsn 2"; SIM="-Ptb_perf.SHIFTER=0 -Ptb_perf.EMAINSN=2" ;;
    # versiones completas, solo para medir cuanto cuestan (no caben en la HX1K)
    shift_full) ASM="-D USE_SHIFT=1 -D USE_EMA=0"; HW="-set Shifter 1 -set EmaInsn 0"; SIM="-Ptb_perf.SHIFTER=1 -Ptb_perf.EMAINSN=0" ;;
    ema_full)   ASM="-D USE_SHIFT=0 -D USE_EMA=1"; HW="-set Shifter 0 -set EmaInsn 1"; SIM="-Ptb_perf.SHIFTER=0 -Ptb_perf.EMAINSN=1" ;;
    final) ASM=""; HW=""; SIM="-Ptb_perf.SHIFTER=2 -Ptb_perf.EMAINSN=0" ;;   # = shift, con los defaults
    *) echo "variante desconocida: $1" >&2; return 1 ;;
  esac
}
