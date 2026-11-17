// tb_rondas: prueba el cambio de ronda sin resetear la placa, que el tb oficial no ve.
// Emula a la maestra igual que tb_proyecto_4.sv, pero con dos rondas:
//   ronda 1: N1 ticks de SERIE desde OFF1 con periodo T1
//   pausa de GAP ns (la maestra no manda nada). Si BTN=1, se aprieta un boton
//            (i_Switch[0]) durante la pausa (soft reset del programa).
//   ronda 2: la maestra vuelve a caja 10000 y 0 acciones, N2 ticks desde OFF2 con periodo T2
// Escribe DEC (formato del tb + columna ronda). scripts/check_rondas.sh compara la
// ronda 2 contra ref/trade_ref.py con --dec0 = lo que quedo en DECISION.
`timescale 1ns/1ps
module tb_rondas;
  parameter string PROGRAMA = "sw/trade.hex";
  string SERIE = "tb/practica.csv", DEC = "build/rondas.csv";
  int OFF1 = 0, N1 = 40, T1 = 1000000, GAP = 20000000, OFF2 = 5000, N2 = 60, T2 = 100000, BTN = 0;
  localparam int CAJA0 = 10000, COMISION = 5, SPI_NS = 9500;

  logic clk = 0;
  always #20 clk = ~clk;
  logic sclk = 0, mosi = 0, cs_n = 1;
  logic [3:0] sw_in = 4'b0;
  wire miso;
  pochoco_soc #(.MemFile(PROGRAMA)) dut (
    .i_Clk(clk), .o_LED(), .i_Switch(sw_in),
    .o_Segment1_A(), .o_Segment1_B(), .o_Segment1_C(), .o_Segment1_D(),
    .o_Segment1_E(), .o_Segment1_F(), .o_Segment1_G(),
    .o_Segment2_A(), .o_Segment2_B(), .o_Segment2_C(), .o_Segment2_D(),
    .o_Segment2_E(), .o_Segment2_F(), .o_Segment2_G(),
    .i_SPI_SCLK(sclk), .i_SPI_MOSI(mosi), .i_SPI_CS_n(cs_n), .o_SPI_MISO(miso));

  int precio [20000];
  task automatic leer_serie;
    int fd, t, r; string enc;
    fd = $fopen(SERIE, "r");
    r = $fgets(enc, fd);
    for (int n = 0; n < 20000; n++) r = $fscanf(fd, "%d,%d\n", t, precio[n]);
    $fclose(fd);
  endtask

  task automatic spi(input logic [7:0] enviar, output logic [7:0] recibido);
    cs_n = 0;
    #1000;
    for (int b = 7; b >= 0; b--) begin
      mosi = enviar[b];
      #500 sclk = 1;
      recibido[b] = (miso === 1'b1);
      #500 sclk = 0;
    end
    #500 cs_n = 1;
  endtask

  int caja, acciones, w;
  task automatic ejecutar(input logic [7:0] decision, input int p);
    int q = decision[5:0];
    case (decision[7:6])
      2'b01: begin
        if (q > (caja - COMISION) / p) q = (caja - COMISION) / p;
        if (q > 0) begin caja -= q * p + COMISION; acciones += q; end
      end
      2'b10: begin
        if (q > acciones) q = acciones;
        if (q > 0 && caja + q * p >= COMISION) begin caja += q * p - COMISION; acciones -= q; end
      end
      default: ;
    endcase
    w = caja + acciones * p;
  endtask

  int perdidos = 0;
  always @(posedge clk) if (dut.u_spi.byte_done && dut.u_spi.new_price_q) perdidos++;

  logic [7:0] d;
  int fd;
  initial begin
    void'($value$plusargs("SERIE=%s", SERIE));
    void'($value$plusargs("DEC=%s", DEC));
    void'($value$plusargs("OFF1=%d", OFF1)); void'($value$plusargs("N1=%d", N1)); void'($value$plusargs("T1=%d", T1));
    void'($value$plusargs("GAP=%d", GAP));
    void'($value$plusargs("OFF2=%d", OFF2)); void'($value$plusargs("N2=%d", N2)); void'($value$plusargs("T2=%d", T2));
    void'($value$plusargs("BTN=%d", BTN));
    leer_serie();
    fd = $fopen(DEC, "w");
    $fdisplay(fd, "ronda,tick,precio,decision,caja,acciones,patrimonio");
    #4000;
    caja = CAJA0; acciones = 0;
    for (int n = 0; n < N1; n++) begin
      spi(precio[OFF1 + n], d); ejecutar(d, precio[OFF1 + n]);
      $fdisplay(fd, "1,%0d,%0d,%02h,%0d,%0d,%0d", n, precio[OFF1 + n], d, caja, acciones, w);
      #(T1 - SPI_NS);
    end
    if (BTN) begin
      #(GAP / 2); sw_in = 4'b0001; #(200000); sw_in = 4'b0000; #(GAP / 2 - 200000);
    end else
      #(GAP);
    caja = CAJA0; acciones = 0;                    // la maestra empieza la ronda nueva
    for (int n = 0; n < N2; n++) begin
      spi(precio[OFF2 + n], d); ejecutar(d, precio[OFF2 + n]);
      $fdisplay(fd, "2,%0d,%0d,%02h,%0d,%0d,%0d", n, precio[OFF2 + n], d, caja, acciones, w);
      #(T2 - SPI_NS);
    end
    $fclose(fd);
    $display("rondas: T1=%0d GAP=%0d T2=%0d BTN=%0d, precios perdidos %0d", T1, GAP, T2, BTN, perdidos);
    $finish;
  end
endmodule
