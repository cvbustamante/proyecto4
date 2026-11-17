// tb_alu_shift: testbench self-checking del shifter de espino_alu.v en sus 3 modos.
//   Shifter=0 (base): SLL/SRL/SRA se ejecutan como ADD
//   Shifter=1 (completo): shifts normales con shamt 0..31
//   Shifter=2 (barato, el de la variante "shift"): SRL/SRA con shamt[2:0]; shamt[4:3]
//              se ignoran; SLL sigue como ADD
// Tambien revisa que ADD/SUB/SLT no cambien.
// Correr: iverilog -g2012 -s tb_alu_shift -o build/tb_alu rtl/espino_core/espino_alu.v tb/tb_alu_shift.sv && vvp -n build/tb_alu
`timescale 1ns/1ps
module tb_alu_shift;
  localparam [3:0] ADD = 0, SUB = 1, SLL = 5, SRL = 6, SRA = 7, SLT = 8;
  logic [3:0]  op;
  logic [31:0] a, b;
  wire  [31:0] r0, r1, r2;
  wire c0, c1, c2;
  espino_alu #(.Shifter(0)) u0 (.operator_i(op), .operand_a_i(a), .operand_b_i(b), .result_o(r0), .cmp_result_o(c0));
  espino_alu #(.Shifter(1)) u1 (.operator_i(op), .operand_a_i(a), .operand_b_i(b), .result_o(r1), .cmp_result_o(c1));
  espino_alu #(.Shifter(2)) u2 (.operator_i(op), .operand_a_i(a), .operand_b_i(b), .result_o(r2), .cmp_result_o(c2));

  int errores = 0, pruebas = 0;
  task automatic chk(input logic [31:0] got, input logic [31:0] exp, input string que);
    pruebas++;
    if (got !== exp) begin
      errores++;
      if (errores < 10) $display("ERROR %s op=%0d a=%h b=%h -> %h (esperado %h)", que, op, a, b, got, exp);
    end
  endtask

  initial begin
    for (int i = 0; i < 30000; i++) begin
      a = $urandom; b = $urandom;
      if (i % 3 == 0) a[31] = 1'b1;
      op = SLL; #1;
      chk(r0, a + b, "base SLL=ADD");
      chk(r1, a << b[4:0], "full SLL");
      chk(r2, a + b, "barato SLL=ADD");
      op = SRL; #1;
      chk(r0, a + b, "base SRL=ADD");
      chk(r1, a >> b[4:0], "full SRL");
      chk(r2, a >> b[2:0], "barato SRL");
      op = SRA; #1;
      chk(r0, a + b, "base SRA=ADD");
      chk(r1, $signed(a) >>> b[4:0], "full SRA");
      chk(r2, $signed(a) >>> b[2:0], "barato SRA");
      op = ADD; #1; chk(r0, a + b, "ADD"); chk(r1, a + b, "ADD"); chk(r2, a + b, "ADD");
      op = SUB; #1; chk(r0, a - b, "SUB"); chk(r1, a - b, "SUB"); chk(r2, a - b, "SUB");
      op = SLT; #1; chk(r2, {31'b0, $signed(a) < $signed(b)}, "SLT");
    end
    // los shamt que usa trade.s en la variante shift: srai 4 y 7
    for (int s = 0; s < 8; s++) begin
      a = -32'sd70000; b = s; op = SRA; #1; chk(r2, $signed(a) >>> s, "srai negativo");
      a =  32'sd65280; b = s; op = SRA; #1; chk(r2, $signed(a) >>> s, "srai positivo");
    end
    $display("tb_alu_shift: %0d pruebas, %0d errores", pruebas, errores);
    if (errores == 0) $display("PASS tb_alu_shift"); else $display("FAIL tb_alu_shift");
    $finish;
  end
endmodule
