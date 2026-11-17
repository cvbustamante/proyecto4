// Copyright 2026 Universidad de los Andes.
// Licensed under the Solderpad Hardware License, Version 0.51 (the "License");
// you may not use this file except in compliance with the License.
// SPDX-License-Identifier: SHL-0.51
//
// Course: Arquitectura de Computadores (2026)
// 
// Authors:
// - Nicolás Villegas <navillegas@miuandes.cl>

module espino_alu #(
  // Proyecto 4: 0 = como el repo base (los shifts se ejecutan como ADD),
  //             1 = barrel shifter completo (SLL/SRL/SRA y sus inmediatos)
  //             2 = shifter barato: solo SRL/SRA con shamt[2:0] (0..7); shamt[4:3]
  //                 se ignoran y SLL sigue como ADD (shift izquierdo = add x,x,x)
  parameter Shifter = 0
) (
  input  wire [3:0]  operator_i,
  input  wire [31:0] operand_a_i,
  input  wire [31:0] operand_b_i,
  output reg  [31:0] result_o,
  output reg         cmp_result_o
);

  localparam [3:0] ALU_ADD  = 4'd0,
                   ALU_SUB  = 4'd1,
                   ALU_XOR  = 4'd2,
                   ALU_OR   = 4'd3,
                   ALU_AND  = 4'd4,
                   ALU_SLL  = 4'd5,
                   ALU_SRL  = 4'd6,
                   ALU_SRA  = 4'd7,
                   ALU_SLT  = 4'd8,
                   ALU_SLTU = 4'd9,
                   ALU_EQ   = 4'd10,
                   ALU_NE   = 4'd11,
                   ALU_LT   = 4'd12,
                   ALU_GE   = 4'd13,
                   ALU_LTU  = 4'd14,
                   ALU_GEU  = 4'd15;

  wire signed [31:0] a_s;
  wire signed [31:0] b_s;
  assign a_s = operand_a_i;
  assign b_s = operand_b_i;

  wire [4:0] shamt;
  assign shamt = operand_b_i[4:0];

  // shifter barato (Shifter = 2): un solo shifter a la derecha de 3 niveles, el bit
  // que entra por arriba es el signo si es SRA y 0 si es SRL
  wire        sh_fill = (operator_i == ALU_SRA) & operand_a_i[31];
  wire [31:0] sh_r1 = shamt[0] ? {sh_fill, operand_a_i[31:1]}  : operand_a_i;
  wire [31:0] sh_r2 = shamt[1] ? {{2{sh_fill}}, sh_r1[31:2]}   : sh_r1;
  wire [31:0] sh_r  = shamt[2] ? {{4{sh_fill}}, sh_r2[31:4]}   : sh_r2;

  // shifter completo (Shifter = 1). Ojo: el SRA va en su propio wire; si se mete en
  // un ternario con operandos sin signo, Verilog lo evalua sin signo y queda logico
  // (lo pillo tb/tb_alu_shift.sv)
  wire [31:0] sh_sll = operand_a_i << shamt;
  wire [31:0] sh_srl = operand_a_i >> shamt;
  wire [31:0] sh_sra = a_s >>> shamt;

  // Comparisons
  wire cmp_eq, cmp_lt, cmp_ltu;
  assign cmp_eq  = (operand_a_i == operand_b_i);
  assign cmp_lt  = (a_s < b_s);
  assign cmp_ltu = (operand_a_i < operand_b_i);

  always @* begin
    case (operator_i)
      ALU_EQ:  cmp_result_o =  cmp_eq;
      ALU_NE:  cmp_result_o = ~cmp_eq;
      ALU_LT:  cmp_result_o =  cmp_lt;
      ALU_GE:  cmp_result_o = ~cmp_lt;
      ALU_LTU: cmp_result_o =  cmp_ltu;
      ALU_GEU: cmp_result_o = ~cmp_ltu;
      default: cmp_result_o = 1'b0;
    endcase
  end

  // Main result
  always @* begin
    case (operator_i)
      ALU_ADD:  result_o = operand_a_i + operand_b_i;
      ALU_SUB:  result_o = operand_a_i - operand_b_i;
      ALU_XOR:  result_o = operand_a_i ^ operand_b_i;
      ALU_OR:   result_o = operand_a_i | operand_b_i;
      ALU_AND:  result_o = operand_a_i & operand_b_i;
      ALU_SLT:  result_o = {31'b0, cmp_lt};
      ALU_SLTU: result_o = {31'b0, cmp_ltu};
      // Shifts: solo si Shifter = 1 (en el base estan deshabilitados para ahorrar LUTs)
      ALU_SLL:  result_o = (Shifter == 1) ? sh_sll : (operand_a_i + operand_b_i);
      ALU_SRL:  result_o = (Shifter == 1) ? sh_srl :
                           (Shifter == 2) ? sh_r   : (operand_a_i + operand_b_i);
      ALU_SRA:  result_o = (Shifter == 1) ? sh_sra :
                           (Shifter == 2) ? sh_r   : (operand_a_i + operand_b_i);
      default:  result_o = operand_a_i + operand_b_i;
    endcase
  end

endmodule