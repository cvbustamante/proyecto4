// tb_isa: prueba de sistema de las instrucciones nuevas dentro del core.
// Corre sw/test_isa.s en pochoco_soc con Shifter=2 y EmaInsn=2 (en simulacion se
// pueden prender las dos aunque juntas no quepan en la HX1K) y revisa la RAM.
// Tambien sirve para ver que el PC de 11 bits no rompe auipc/jal.
// Correr: ver scripts/run_unit_tbs.sh
`timescale 1ns/1ps
module tb_isa;
  parameter string PROGRAMA = "build/test_isa.hex";
  logic clk = 0;
  always #20 clk = ~clk;
  pochoco_soc #(.MemFile(PROGRAMA), .Shifter(2), .EmaInsn(2)) dut (
    .i_Clk(clk), .o_LED(), .i_Switch(4'b0),
    .o_Segment1_A(), .o_Segment1_B(), .o_Segment1_C(), .o_Segment1_D(),
    .o_Segment1_E(), .o_Segment1_F(), .o_Segment1_G(),
    .o_Segment2_A(), .o_Segment2_B(), .o_Segment2_C(), .o_Segment2_D(),
    .o_Segment2_E(), .o_Segment2_F(), .o_Segment2_G(),
    .i_SPI_SCLK(1'b0), .i_SPI_MOSI(1'b0), .i_SPI_CS_n(1'b1), .o_SPI_MISO());

  int LISTO, RES;     // direcciones (palabras), se pasan por plusargs desde los simbolos
  int AUIPC_PC, JAL_PC;
  int errores = 0;
  task automatic chk(input int i, input logic [31:0] exp, input string que);
    logic [31:0] got = dut.u_ram.mem[RES + i];
    if (got !== exp) begin errores++; $display("ERROR %s: %h (esperado %h)", que, got, exp); end
    else $display("ok   %s = %0d", que, $signed(got));
  endtask
  function automatic logic [31:0] ema(input logic [31:0] a, b, input int k);
    logic signed [31:0] d, s; d = b - a; s = d >>> k; return a + s;
  endfunction

  initial begin
    logic signed [31:0] x1 = -70000;
    void'($value$plusargs("LISTO=%d", LISTO));
    void'($value$plusargs("RES=%d", RES));
    void'($value$plusargs("AUIPC=%h", AUIPC_PC));
    void'($value$plusargs("JAL=%h", JAL_PC));
    wait (dut.u_ram.mem[LISTO] == 1);
    for (int s = 0; s < 8; s++) chk(s, x1 >>> s, $sformatf("srai %0d", s));
    chk(8, 32'(x1) >> 3, "srli 3");
    chk(9, 65280 >> 7, "srli 7");
    chk(10, ema(12345, 65280, 1), "ema1");
    chk(11, ema(12345, 65280, 4), "ema4");
    chk(12, ema(12345, 65280, 7), "ema7");
    chk(13, ema(65280, 12345, 4), "ema4 bajando");
    chk(14, AUIPC_PC, "auipc x5, 0 (= su PC)");
    chk(15, JAL_PC + 4, "jal link (= PC + 4)");
    $display("tb_isa: %0d errores", errores);
    if (errores == 0) $display("PASS tb_isa"); else $display("FAIL tb_isa");
    $finish;
  end
  initial begin #2000000; $display("FAIL tb_isa (timeout)"); $finish; end
endmodule
