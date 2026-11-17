#!/bin/bash
# Equivalencia ref (Python) <-> trade.s (RTL), decision por decision.
#  1) serie de practica completa con el tb oficial (R3, 20000 ticks): usa el
#     decisiones.csv que deja scripts/run_tb_oficial.sh r3_20k (lo corre si no esta)
#  2) series sinteticas (tb/sint/*.csv) con tb/tb_perf.sv y +SERIE=, periodo 30 us
#     (las decisiones no dependen del periodo mientras se cumpla el deadline; 30 us
#     deja 512 ciclos y el peor caso medido es mucho menor). Variante: la que se pase
#     como argumento (default: final).
# Logs en results/equivalencia/. Sale con error si hay alguna diferencia.
cd "$(dirname "$0")/.."
v=${1:-final}
out=results/equivalencia
mkdir -p $out
ok=1
python3 ref/trade_ref.py --csv results/decisiones_ref.csv > $out/ref_practica.txt
grep -q "aprobados" results/tb_oficial/r3_20k.log 2>/dev/null || bash scripts/run_tb_oficial.sh r3_20k 100000 20000 > /dev/null
diff results/tb_oficial/decisiones_r3_20k.csv results/decisiones_ref.csv > $out/diff_practica.txt
n=$(wc -l < $out/diff_practica.txt)
echo "practica.csv (tb oficial, 20000 ticks, R3): $n lineas de diff" | tee $out/resumen.txt
[ "$n" = "0" ] || ok=0
[ -d tb/sint ] || python3 ref/sinteticas.py > /dev/null
for s in tb/sint/*.csv; do
  nom=$(basename $s .csv)
  ( python3 ref/trade_ref.py $s --csv $out/ref_$nom.csv > /dev/null
    # si ya hay una corrida completa de esta serie, se reutiliza (borrar el log para repetir)
    grep -q "aprobados" results/$v/sim_sint_$nom.log 2>/dev/null || bash scripts/sim_variant.sh $v $s 30000 20000 sint_$nom > /dev/null 2>&1
    diff results/$v/dec_sint_$nom.csv $out/ref_$nom.csv > $out/diff_$nom.txt
    c=$(grep -c "PASS" results/$v/sim_sint_$nom.log)
    echo "$nom: $(wc -l < $out/diff_$nom.txt) lineas de diff, tb $c/4 PASS" ) &
done | sort >> $out/resumen.txt
wait
cat $out/resumen.txt
grep -q "[1-9][0-9]* lineas de diff" $out/resumen.txt && ok=0
[ $ok = 1 ] && echo "EQUIVALENCIA OK" | tee -a $out/resumen.txt || { echo "HAY DIFERENCIAS" | tee -a $out/resumen.txt; exit 1; }
