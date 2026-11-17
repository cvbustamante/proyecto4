// tb_ema: testbench self-checking de rtl/espino_core/espino_ema.v
// Compara contra el modelo res = a + ((b - a) >>> k) en 32 bits.
//   Version 1: a, b cualquiera, k 0..15
//   Version 2: a, b en el rango que usa trade.s (y en el que la version de 20 bits es
//              exacta): |a|, |b| < 2^18, k 0..7. Ademas trayectorias reales de EMA Q8.
// Correr: iverilog -g2012 -s tb_ema -o build/tb_ema rtl/espino_core/espino_ema.v tb/tb_ema.sv && vvp -n build/tb_ema
`timescale 1ns/1ps
module tb_ema;
  logic [31:0] a, b;
  logic [3:0]  k;
  wire  [31:0] r1, r2;
  espino_ema #(.Version(1)) u1 (.a_i(a), .b_i(b), .k_i(k), .res_o(r1));
  espino_ema #(.Version(2)) u2 (.a_i(a), .b_i(b), .k_i(k), .res_o(r2));

  int errores = 0, pruebas = 0;

  function automatic logic [31:0] modelo(input logic [31:0] x, input logic [31:0] y, input int kk);
    logic signed [31:0] d, sh;
    d  = y - x;
    sh = d >>> kk;          // en su propia variable: si no, la suma lo vuelve sin signo
    return x + sh;
  endfunction

  task automatic chk(input logic [31:0] got, input logic [31:0] exp, input string que);
    pruebas++;
    if (got !== exp) begin
      errores++;
      if (errores < 10) $display("ERROR %s: a=%0d b=%0d k=%0d -> %0d (esperado %0d)", que,
                                 $signed(a), $signed(b), k, $signed(got), $signed(exp));
    end
  endtask

  initial begin
    // version 1: 32 bits completos
    for (int i = 0; i < 20000; i++) begin
      a = $urandom; b = $urandom; k = $urandom % 16;
      #1 chk(r1, modelo(a, b, k), "v1 aleatorio");
    end
    // version 2: rango valido
    for (int i = 0; i < 20000; i++) begin
      a = $signed($urandom % (1 << 19)) - (1 << 18);
      b = $signed($urandom % (1 << 19)) - (1 << 18);
      k = $urandom % 8;
      #1 chk(r2, modelo(a, b, k), "v2 aleatorio");
      chk(r1, modelo(a, b, k), "v1 rango chico");
    end
    // bordes: precios Q8 entre 0 y 255*256
    for (int pa = 0; pa <= 255; pa += 15)
      for (int pb = 0; pb <= 255; pb += 17)
        for (int kk = 0; kk < 8; kk++) begin
          a = pa * 256 + (pa % 7); b = pb * 256; k = kk;
          #1 chk(r2, modelo(a, b, k), "v2 bordes Q8");
        end
    // trayectoria de EMA como en trade.s (K=4 y K=7) con precios al azar
    begin
      logic [31:0] ea, eb, ma, mb;
      ea = 150 * 256; eb = ea; ma = ea; mb = eb;
      for (int t = 0; t < 5000; t++) begin
        b = ($urandom % 255 + 1) * 256;
        a = ea; k = 4; #1; ea = r2; ma = modelo(ma, b, 4); chk(ea, ma, "EMA K=4");
        a = eb; k = 7; #1; eb = r2; mb = modelo(mb, b, 7); chk(eb, mb, "EMA K=7");
      end
    end
    $display("tb_ema: %0d pruebas, %0d errores", pruebas, errores);
    if (errores == 0) $display("PASS tb_ema"); else $display("FAIL tb_ema");
    $finish;
  end
endmodule
