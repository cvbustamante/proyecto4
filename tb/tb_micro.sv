// tb_micro: corre sw/micro.s (generado por scripts/gen_micro.py) y saca los ciclos que
// midio el propio programa con el contador de ciclos MMIO. Con Shifter=2 y EmaInsn=2
// para poder medir tambien srai y ema4. scripts/micro.sh arma la tabla.
`timescale 1ns/1ps
module tb_micro;
  parameter string PROGRAMA = "build/micro.hex";
  logic clk = 0;
  always #20 clk = ~clk;
  pochoco_soc #(.MemFile(PROGRAMA), .Shifter(2), .EmaInsn(2)) dut (
    .i_Clk(clk), .o_LED(), .i_Switch(4'b0),
    .o_Segment1_A(), .o_Segment1_B(), .o_Segment1_C(), .o_Segment1_D(),
    .o_Segment1_E(), .o_Segment1_F(), .o_Segment1_G(),
    .o_Segment2_A(), .o_Segment2_B(), .o_Segment2_C(), .o_Segment2_D(),
    .o_Segment2_E(), .o_Segment2_F(), .o_Segment2_G(),
    .i_SPI_SCLK(1'b0), .i_SPI_MOSI(1'b0), .i_SPI_CS_n(1'b1), .o_SPI_MISO());
  int LISTO, RES, N;
  initial begin
    void'($value$plusargs("LISTO=%d", LISTO));
    void'($value$plusargs("RES=%d", RES));
    void'($value$plusargs("N=%d", N));
    wait (dut.u_ram.mem[LISTO] == 1);
    for (int i = 0; i < N; i++) $display("%0d,%0d", i, dut.u_ram.mem[RES + i]);
    $finish;
  end
  initial begin #5000000; $display("timeout"); $finish; end
endmodule
