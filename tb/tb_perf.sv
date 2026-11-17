// tb_perf: copia del tb oficial (tb_proyecto_4.sv) con mediciones extra.
// La maestra, la contabilidad y los 4 checks son los mismos. Lo que agrega:
//   - serie, periodo, ticks y archivos de salida por plusargs (el oficial no se toca)
//   - por cada tick: instrucciones retiradas (IC), ciclos, CPI y tiempo entre
//     byte_done y la primera escritura a DECISION -> +PERF=archivo.csv
//   - perfil: ciclos por PC (todo el run y solo dentro de la ventana precio->decision)
//     -> +PROF=archivo.csv. Cada ciclo se le carga a la instruccion que esta en ID;
//     la burbuja despues de un salto se le carga al salto.
//   - lo que hace el programa despues de DECISION tambien se mide (ciclos hasta volver
//     al polling, columna "post") para ver que entra en el periodo.
//
// Correr (desde la raiz):
//   iverilog -g2012 -s tb_perf -P tb_perf.PROGRAMA=\"sw/trade.hex\" -o /tmp/perf \
//     $(yosys-config --datdir)/ice40/cells_sim.v rtl/*.v rtl/espino_core/*.v tb/tb_perf.sv
//   vvp -n /tmp/perf +SERIE=tb/practica.csv +PERIODO=100000 +NTICKS=20000 \
//     +DEC=decisiones.csv +PERF=results/perf_sw.csv +PROF=results/prof_sw.csv

`timescale 1ns/1ps

module tb_perf;

  parameter string PROGRAMA = "sw/trade.hex";
  // variante de hardware (se pasan con -P tb_perf.SHIFTER=1, etc.)
  parameter int SHIFTER = 2;   // defaults = variante final
  parameter int EMAINSN = 0;

  string SERIE = "tb/practica.csv";
  string DEC   = "decisiones.csv";
  string PERF  = "";
  string PROF  = "";
  string POLL  = "";        // etiqueta del poll (PC en hex) para medir "post"
  int    PERIODO_NS = 100000;
  int    NTICKS     = 2000;

  localparam int CAJA0    = 10000;
  localparam int COMISION = 5;
  localparam int SPI_NS   = 9500;

  logic clk = 0;
  always #20 clk = ~clk;

  logic sclk = 0, mosi = 0, cs_n = 1;
  logic [3:0] sw_in = 4'b0000;
  wire  miso;

  pochoco_soc #(.MemFile(PROGRAMA), .Shifter(SHIFTER), .EmaInsn(EMAINSN)) dut (
    .i_Clk(clk), .o_LED(), .i_Switch(sw_in),
    .o_Segment1_A(), .o_Segment1_B(), .o_Segment1_C(), .o_Segment1_D(),
    .o_Segment1_E(), .o_Segment1_F(), .o_Segment1_G(),
    .o_Segment2_A(), .o_Segment2_B(), .o_Segment2_C(), .o_Segment2_D(),
    .o_Segment2_E(), .o_Segment2_F(), .o_Segment2_G(),
    .i_SPI_SCLK(sclk), .i_SPI_MOSI(mosi), .i_SPI_CS_n(cs_n), .o_SPI_MISO(miso));

  int precio [20000];

  task automatic leer_serie;
    int fd, t, r;
    string encabezado;
    fd = $fopen(SERIE, "r");
    if (fd == 0) begin $display("ERROR: no se encontro %s", SERIE); $finish; end
    r = $fgets(encabezado, fd);
    for (int n = 0; n < NTICKS; n++) r = $fscanf(fd, "%d,%d\n", t, precio[n]);
    $fclose(fd);
  endtask

  int bits_x = 0;

  task automatic spi(input logic [7:0] enviar, output logic [7:0] recibido);
    cs_n = 0;
    #1000;
    for (int b = 7; b >= 0; b--) begin
      mosi = enviar[b];
      #500 sclk = 1;
      if (miso !== 1'b0 && miso !== 1'b1) bits_x++;
      recibido[b] = (miso === 1'b1);
      #500 sclk = 0;
    end
    #500 cs_n = 1;
  endtask

  int caja = CAJA0, acciones = 0, w = CAJA0, peak = CAJA0, max_dd = 0;
  int ordenes = 0;

  task automatic ejecutar(input logic [7:0] decision, input int p);
    int q = decision[5:0];
    case (decision[7:6])
      2'b01: begin
        if (q > (caja - COMISION) / p) q = (caja - COMISION) / p;
        if (q > 0) begin caja -= q * p + COMISION; acciones += q; ordenes++; end
      end
      2'b10: begin
        if (q > acciones) q = acciones;
        if (q > 0 && caja + q * p >= COMISION) begin caja += q * p - COMISION; acciones -= q; ordenes++; end
      end
      default: ;
    endcase
    w = caja + acciones * p;
    if (w > peak) peak = w;
    if (peak - w > max_dd) max_dd = peak - w;
  endtask

  // mediciones (mismo criterio que el oficial para "ciclos")
  int ciclos = 0, peor_caso = 0, respuestas = 0, precios_perdidos = 0;
  int ic = 0, post = 0, peor_post = 0, tick_med = 0;
  bit esperando = 0, en_post = 0;
  int fperf = 0;
  int unsigned poll_pc = 32'hFFFFFFFF;

  // perfil por PC (palabras)
  longint prof_all [512];
  longint prof_win [512];
  longint ret_all  [512];
  int last_pc = 0;

  wire        retire = dut.u_core.u_id.commit;
  wire        idv    = dut.u_core.u_id.instr_valid_i;
  wire [31:0] pcid   = dut.u_core.u_id.pc_id_i;

  always @(posedge clk) begin
    int idx;
    ciclos++;
    // perfil
    if (dut.rst_core_ni) begin
      idx = idv ? pcid[10:2] : last_pc;
      prof_all[idx]++;
      if (esperando) prof_win[idx]++;
      if (retire) begin ret_all[pcid[10:2]]++; last_pc = pcid[10:2]; end
    end
    if (en_post) begin
      post++;
      if (idv && pcid == poll_pc) begin
        en_post = 0;
        if (post > peor_post) peor_post = post;
      end
    end
    if (dut.u_spi.byte_done) begin
      if (dut.u_spi.new_price_q) precios_perdidos++;
      ciclos = 0;
      ic = 0;
      esperando = 1;
    end else if (esperando && dut.u_spi.wr && dut.u_spi.off == 2) begin
      if (ciclos > peor_caso) peor_caso = ciclos;
      respuestas++;
      esperando = 0;
      if (retire) ic++;          // el sw a DECISION tambien cuenta
      if (fperf) $fdisplay(fperf, "%0d,%0d,%0d,%0.3f,%0.3f", tick_med, ic, ciclos,
                           (ic > 0) ? real'(ciclos) / ic : 0.0, ciclos * 0.04);
      tick_med++;
      post = 0;
      en_post = (poll_pc != 32'hFFFFFFFF);
    end else if (esperando && retire) begin
      ic++;
    end
  end

  int total_tests = 0, tests_aprobados = 0;

  task automatic chequear(input bit ok, input string nombre);
    total_tests++;
    if (ok) begin tests_aprobados++; $display("PASS %s", nombre); end
    else $display("FAIL %s", nombre);
  endtask

  logic [7:0] decision;
  int fd, ref_q, ref_w, presupuesto, fp;

  initial begin
    void'($value$plusargs("SERIE=%s", SERIE));
    void'($value$plusargs("DEC=%s", DEC));
    void'($value$plusargs("PERF=%s", PERF));
    void'($value$plusargs("PROF=%s", PROF));
    void'($value$plusargs("PERIODO=%d", PERIODO_NS));
    void'($value$plusargs("NTICKS=%d", NTICKS));
    void'($value$plusargs("POLL=%h", poll_pc));
    for (int i = 0; i < 512; i++) begin prof_all[i] = 0; prof_win[i] = 0; ret_all[i] = 0; end
    leer_serie();
    if (PERF != "") begin
      fperf = $fopen(PERF, "w");
      $fdisplay(fperf, "tick,ic,ciclos,cpi,us");
    end
    fd = $fopen(DEC, "w");
    $fdisplay(fd, "tick,precio,decision,caja,acciones,patrimonio");
    #4000;

    for (int n = 0; n < NTICKS; n++) begin
      spi(precio[n], decision);
      ejecutar(decision, precio[n]);
      $fdisplay(fd, "%0d,%0d,%02h,%0d,%0d,%0d", n, precio[n], decision, caja, acciones, w);
      #(PERIODO_NS - SPI_NS);
    end
    $fclose(fd);
    if (fperf) $fclose(fperf);
    if (PROF != "") begin
      fp = $fopen(PROF, "w");
      $fdisplay(fp, "pc,ciclos_total,ciclos_ventana,retiradas");
      for (int i = 0; i < 512; i++)
        if (prof_all[i] || ret_all[i]) $fdisplay(fp, "%04h,%0d,%0d,%0d", i * 4, prof_all[i], prof_win[i], ret_all[i]);
      $fclose(fp);
    end

    ref_q       = (CAJA0 - COMISION) / precio[0];
    ref_w       = CAJA0 - COMISION - ref_q * precio[0] + ref_q * precio[NTICKS - 1];
    presupuesto = (PERIODO_NS - SPI_NS) / 40;

    $display("Serie: %s  periodo %0d ns  ticks %0d", SERIE, PERIODO_NS, NTICKS);
    $display("Patrimonio final:          %0d", w);
    $display("Ordenes ejecutadas:        %0d", ordenes);
    $display("Perdida maxima:            %0d", max_dd);
    $display("No operar:                 %0d", CAJA0);
    $display("Comprar y mantener:        %0d", ref_w);
    $display("Peor caso precio->decision: %0d ciclos (disponibles: %0d)", peor_caso, presupuesto);
    if (poll_pc != 32'hFFFFFFFF)
      $display("Peor caso decision->poll:   %0d ciclos", peor_post);

    chequear(bits_x == 0,           "MISO sin valores X");
    chequear(respuestas > 0,        "el programa escribe DECISION");
    chequear(precios_perdidos == 0, "el programa lee todos los precios");
    chequear(peor_caso < presupuesto, "la decision llega antes del siguiente tick");

    $display("Testbenchs aprobados: %0d/%0d", tests_aprobados, total_tests);
    $finish;
  end

endmodule
