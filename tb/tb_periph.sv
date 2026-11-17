// tb_periph: testbench self-checking de los contadores de rtl/pochoco_periph.v
//   - contador de ciclos (0x0C): avanza 1 por ciclo
//   - instrucciones retiradas (0x10): cuenta pulsos de retire
//   - peor latencia (0x14, LatW > 0): igual criterio que el tb oficial
//     (byte_done en el ciclo 0, primera escritura a DECISION en el ciclo k -> k)
//   - botones sincronizados (0x08) y LEDs/display
// Correr: iverilog -g2012 -s tb_periph -o build/tb_periph rtl/pochoco_periph.v tb/tb_periph.sv && vvp -n build/tb_periph
`timescale 1ns/1ps
module tb_periph;
  logic clk = 0, rst_n = 0;
  always #20 clk = ~clk;
  logic sel = 0, req = 0, we = 0;
  logic [7:0]  addr = 0;
  logic [31:0] wdata = 0;
  wire  [31:0] rdata;
  wire  [3:0]  leds;
  logic [3:0]  btn = 0;
  wire  [6:0]  s1, s2;
  logic retire = 0, bdone = 0, decwr = 0;

  pochoco_periph #(.CycW(32), .RetW(16), .LatW(16)) dut (
    .clk_i(clk), .rst_ni(rst_n), .sel_i(sel), .req_i(req), .we_i(we), .addr_i(addr),
    .wdata_i(wdata), .rdata_o(rdata), .leds_o(leds), .btn_i(btn), .seg1_o(s1), .seg2_o(s2),
    .retire_i(retire), .byte_done_i(bdone), .dec_wr_i(decwr));

  int errores = 0, pruebas = 0;
  task automatic chk(input logic [31:0] got, input logic [31:0] exp, input string que);
    pruebas++;
    if (got !== exp) begin errores++; $display("ERROR %s: %0d (esperado %0d)", que, got, exp); end
  endtask

  // lectura MMIO como la hace el core: req un ciclo, el dato esta al ciclo siguiente
  task automatic leer(input [7:0] a, output logic [31:0] v);
    @(negedge clk); sel = 1; req = 1; we = 0; addr = a;
    @(negedge clk); sel = 0; req = 0; v = rdata;
  endtask
  task automatic escribir(input [7:0] a, input [31:0] d);
    @(negedge clk); sel = 1; req = 1; we = 1; addr = a; wdata = d;
    @(negedge clk); sel = 0; req = 0; we = 0;
  endtask

  logic [31:0] c1, c2, v;
  initial begin
    repeat (3) @(negedge clk); rst_n = 1;
    // ciclos: dos lecturas separadas por N ciclos difieren en N + 2 (lo que tarda leer)
    leer(8'h0C, c1); repeat (100) @(negedge clk); leer(8'h0C, c2);
    chk(c2 - c1, 102, "contador de ciclos");
    // instret: 37 pulsos
    leer(8'h10, c1);
    repeat (37) begin @(negedge clk); retire = 1; @(negedge clk); retire = 0; end
    leer(8'h10, c2);
    chk(c2 - c1, 37, "instret");
    // latencia: byte_done se ve en el flanco 0 y DECISION en el flanco 49 -> 49
    // (el tb oficial tambien daria 49: ciclos = 0 con byte_done y +1 por flanco)
    @(negedge clk); bdone = 1; @(negedge clk); bdone = 0;
    repeat (48) @(negedge clk);
    decwr = 1; @(negedge clk); decwr = 0;
    leer(8'h14, v); chk(v, 49, "latencia 49");
    // una mas corta no cambia el peor caso; otra escritura despues no cuenta
    @(negedge clk); bdone = 1; @(negedge clk); bdone = 0;
    repeat (9) @(negedge clk); decwr = 1; @(negedge clk); decwr = 0;
    repeat (200) @(negedge clk); decwr = 1; @(negedge clk); decwr = 0;
    leer(8'h14, v); chk(v, 49, "peor caso se mantiene");
    // borrar
    escribir(8'h14, 0); leer(8'h14, v); chk(v, 0, "borrar peor caso");
    // botones pasan por 2 FF
    btn = 4'b0101; repeat (3) @(negedge clk); leer(8'h08, v); chk(v, 5, "botones");
    // LEDs y display
    escribir(8'h04, 32'hA); chk(leds, 4'hA, "LEDs");
    escribir(8'h00, 32'h3C); chk(s1, 7'b1001111, "display alto (3)"); chk(s2, 7'b0111001, "display bajo (C)");
    $display("tb_periph: %0d pruebas, %0d errores", pruebas, errores);
    if (errores == 0) $display("PASS tb_periph"); else $display("FAIL tb_periph");
    $finish;
  end
endmodule
