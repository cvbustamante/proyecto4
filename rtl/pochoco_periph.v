// Copyright 2026 Universidad de los Andes.
// Licensed under the Solderpad Hardware License, Version 0.51 (the "License");
// you may not use this file except in compliance with the License.
// SPDX-License-Identifier: SHL-0.51
//
// Course: Arquitectura de Computadores (2026)
//
// Authors:
// - Nicolás Villegas <navillegas@miuandes.cl>
//
// Proyecto 4: le agregamos contadores para medir en la placa.
// Offsets (base 0x8000_0000):
//   0x00 display (byte en hex)      W
//   0x04 LEDs                       W
//   0x08 botones (sincronizados)    R
//   0x0C contador de ciclos         R   free-running, CycW bits
//   0x10 instrucciones retiradas    R   tipo minstret, RetW bits (0 = no existe)
//   0x14 peor latencia              R/W ciclos max entre byte_done y escribir DECISION,
//                                       escribir cualquier cosa lo deja en 0 (LatW = 0: no existe)
// La decodificacion mira solo off[2:0] para ahorrar LUTs (hay alias cada 32 B).
// La HX1K esta casi llena (el SoC base usa 1077 de 1280 LCs), por eso los anchos
// son parametros: cada bit de contador cuesta ~1 LC mas su parte del mux de lectura.

module pochoco_periph #(
  parameter CycW = 32,
  parameter RetW = 16,
  parameter LatW = 16
) (
  input  wire        clk_i,
  input  wire        rst_ni,
  input  wire        sel_i,
  input  wire        req_i,
  input  wire        we_i,
  input  wire [7:0]  addr_i,
  input  wire [31:0] wdata_i,
  output reg  [31:0] rdata_o,
  output wire [3:0]  leds_o,
  input  wire [3:0]  btn_i,
  output wire [6:0]  seg1_o,
  output wire [6:0]  seg2_o,

  // eventos para los contadores
  input  wire        retire_i,     // el core retiro una instruccion
  input  wire        byte_done_i,  // llego un precio por SPI
  input  wire        dec_wr_i      // la CPU escribio DECISION
);

  wire [5:0] off    = addr_i[7:2];
  wire       access = sel_i & req_i;

  // LEDs y display
  reg [3:0]  led_q;
  reg [7:0]  digit_q;

  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      led_q   <= 4'b0;
      digit_q <= 8'b0;
    end else if (access & we_i) begin
      case (off[2:0])
        3'd0: digit_q <= wdata_i[7:0];
        3'd1: led_q   <= wdata_i[3:0];
        default: ;
      endcase
    end
  end

  assign leds_o = led_q;

  // sincronizador de 2 FF para los botones (igual que en el P2)
  reg [3:0] btn_meta_q, btn_sync_q;
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) begin
      btn_meta_q <= 4'b0;
      btn_sync_q <= 4'b0;
    end else begin
      btn_meta_q <= btn_i;
      btn_sync_q <= btn_meta_q;
    end
  end

  // contador de ciclos
  reg [CycW-1:0] cyc_q;
  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) cyc_q <= {CycW{1'b0}};
    else         cyc_q <= cyc_q + 1'b1;
  end
  wire [31:0] cyc_rd = cyc_q;

  // contador de instrucciones retiradas
  wire [31:0] ret_rd;
  generate if (RetW > 0) begin : g_ret
    reg [RetW-1:0] ret_q;
    always @(posedge clk_i or negedge rst_ni) begin
      if (!rst_ni)       ret_q <= {RetW{1'b0}};
      else if (retire_i) ret_q <= ret_q + 1'b1;
    end
    assign ret_rd = ret_q;
  end else begin : g_noret
    assign ret_rd = 32'b0;
  end endgenerate

  // latencia precio -> decision, medida igual que el tb oficial:
  // parte en 0 con byte_done, cuenta ciclos y con la primera escritura a DECISION
  // guarda el maximo. Satura en vez de dar la vuelta.
  wire [31:0] worst_rd;
  generate if (LatW > 0) begin : g_lat
    reg [LatW-1:0] lat_q, worst_q;
    reg            midiendo_q;
    wire           clr_worst = access & we_i & (off[2:0] == 3'd5);
    wire [LatW-1:0] lat_n = lat_q + 1'b1;
    always @(posedge clk_i or negedge rst_ni) begin
      if (!rst_ni) begin
        lat_q      <= {LatW{1'b0}};
        worst_q    <= {LatW{1'b0}};
        midiendo_q <= 1'b0;
      end else begin
        if (byte_done_i) begin
          lat_q      <= {LatW{1'b0}};
          midiendo_q <= 1'b1;
        end else if (midiendo_q) begin
          if (dec_wr_i) begin
            midiendo_q <= 1'b0;
            if (lat_n > worst_q) worst_q <= lat_n;
          end else if (~&lat_q) begin
            lat_q <= lat_n;
          end
        end
        if (clr_worst) worst_q <= {LatW{1'b0}};
      end
    end
    assign worst_rd = worst_q;
  end else begin : g_nolat
    assign worst_rd = 32'b0;
  end endgenerate

  function [6:0] hex2seg;
    input [3:0] hex;
    begin
      case (hex)
        4'h0: hex2seg = 7'b0111111;
        4'h1: hex2seg = 7'b0000110;
        4'h2: hex2seg = 7'b1011011;
        4'h3: hex2seg = 7'b1001111;
        4'h4: hex2seg = 7'b1100110;
        4'h5: hex2seg = 7'b1101101;
        4'h6: hex2seg = 7'b1111101;
        4'h7: hex2seg = 7'b0000111;
        4'h8: hex2seg = 7'b1111111;
        4'h9: hex2seg = 7'b1101111;
        4'hA: hex2seg = 7'b1110111;
        4'hB: hex2seg = 7'b1111100;
        4'hC: hex2seg = 7'b0111001;
        4'hD: hex2seg = 7'b1011110;
        4'hE: hex2seg = 7'b1111001;
        4'hF: hex2seg = 7'b1110001;
        default: hex2seg = 7'b0000000;
      endcase
    end
  endfunction

  assign seg1_o = hex2seg(digit_q[7:4]);
  assign seg2_o = hex2seg(digit_q[3:0]);

  always @(posedge clk_i or negedge rst_ni) begin
    if (!rst_ni) rdata_o <= 32'b0;
    else if (access & ~we_i) begin
      case (off[2:0])
        3'd2:    rdata_o <= {28'b0, btn_sync_q};
        3'd3:    rdata_o <= cyc_rd;
        3'd4:    rdata_o <= ret_rd;
        3'd5:    rdata_o <= worst_rd;
        default: rdata_o <= 32'b0;
      endcase
    end
  end

endmodule
