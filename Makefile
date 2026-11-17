# Pochoco Trader (Proyecto 4). Basado en el Makefile del repo base.
#
#   make                       sintetiza la variante final con sw/trade.hex y programa
#   make bin                   solo genera el bitstream
#   make VARIANT=sw ...        otras variantes: mejor usar scripts/build_variant.sh <variante>
#   make clean
#
# Lo que cambia respecto del base:
#   - nextpnr con --freq 25 (sin eso chequea timing a 12 MHz) y --report
#   - todo queda en build/$(VARIANT)/ y los logs en results/$(VARIANT)/
#   - CHPARAM permite elegir la variante de hardware sin tocar el RTL

TOP     := pochoco_soc
PCF     := goboard.pcf
VARIANT ?= final
FREQ    ?= 25
HEX     ?= sw/trade.hex
CHPARAM ?=

SRC   := $(wildcard ./rtl/*.v ./rtl/espino_core/*.v)
BUILD := build/$(VARIANT)
RES   := results/$(VARIANT)

JSON := $(BUILD)/$(TOP).json
ASC  := $(BUILD)/$(TOP).asc
BIN  := $(BUILD)/$(TOP).bin

.PHONY: all bin prog clean

all: prog

bin: $(BIN)

sw/trade.hex: sw/trade.s tools/pochoasm.py
	python3 tools/pochoasm.py sw/trade.s -o sw/trade.hex

$(JSON): $(SRC) $(HEX)
	mkdir -p $(BUILD) $(RES)
	yosys -q -l $(RES)/yosys.log -p "read_verilog $(SRC); chparam -set MemFile \"$(HEX)\" $(CHPARAM) $(TOP); synth_ice40 -top $(TOP) -json $(JSON); tee -o $(RES)/yosys_stat.txt stat"

$(ASC): $(JSON) $(PCF)
	nextpnr-ice40 --hx1k --package vq100 --freq $(FREQ) --json $(JSON) --pcf $(PCF) --asc $(ASC) \
		--report $(BUILD)/report.json -l $(RES)/nextpnr.log
	cp $(BUILD)/report.json $(RES)/nextpnr_report.json

$(BIN): $(ASC)
	icepack $(ASC) $(BIN)

prog: $(BIN)
	iceprog $(BIN)

clean:
	rm -rf build
