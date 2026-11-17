// Proyecto 4: datapath de la instruccion custom-0 "emaK rd, rs1, rs2".
//   res = a + ((b - a) >>> k)
// Es la actualizacion de una media movil exponencial con alfa = 2^-k.
//   Version 1: 32 bits, k de 4 bits (0..15)
//   Version 2: 20 bits, k de 3 bits (0..7). Es la que cabe en la HX1K. Sirve si a y b
//              caben en 19 bits con signo (EMAs Q8 de precios de 8 bits son < 2^16).
// Lo usa espino_id_stage cuando EmaInsn != 0. Testbench: tb/tb_ema.sv

module espino_ema #(
  parameter Version = 2
) (
  input  wire [31:0] a_i,
  input  wire [31:0] b_i,
  input  wire [3:0]  k_i,
  output wire [31:0] res_o
);

  generate if (Version == 1) begin : g_32
    wire signed [31:0] dif = b_i - a_i;
    wire signed [31:0] sh  = dif >>> k_i;
    assign res_o = a_i + sh;
  end else begin : g_20
    wire signed [19:0] dif = b_i[19:0] - a_i[19:0];
    wire signed [19:0] sh  = dif >>> k_i[2:0];
    wire        [19:0] s20 = a_i[19:0] + sh;
    assign res_o = {{12{s20[19]}}, s20};
  end endgenerate

endmodule
