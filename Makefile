PYTHON ?= python3
IVERILOG ?= iverilog
VVP ?= vvp
NGSPICE ?= ngspice
PDK_LIB ?= $(PDK_ROOT)/sky130A/libs.tech/ngspice/sky130.lib.spice
RTL = rtl/acim_ctrl.sv rtl/acim_top.sv
TEST = tests/array_model.sv tests/controller_tb.sv
SPICE = $(PYTHON) tests/spice.py --pdk "$(PDK_LIB)" --ngspice "$(NGSPICE)"

.PHONY: test ideal rtl demo netlist spice replay application offset guard schematics power wide-supply
test: ideal rtl demo
ideal:
	$(PYTHON) tests/golden.py
build/controller.vvp: $(RTL) $(TEST)
	mkdir -p build
	$(IVERILOG) $(IVFLAGS) -g2012 -s controller_tb -o $@ $^
rtl: build/controller.vvp
	$(VVP) $(VVPFLAGS) $<
netlist:
	$(PYTHON) analog/generate.py analog/acim_array.spice
spice:
	$(SPICE) --suite directed --work build/full_tt
replay: build/controller.vvp
	$(VVP) $(VVPFLAGS) $< +TRACE=build/rtl.csv
	$(SPICE) --rtl-trace build/rtl.csv --work build/replay

demo: build/controller.vvp
	$(VVP) $(VVPFLAGS) $< +DEMO
application:
	$(SPICE) --suite application --work build/application
offset:
	$(PYTHON) tests/offset.py --pdk "$(PDK_LIB)" --ngspice "$(NGSPICE)" --work build/offset
guard:
	$(SPICE) --columns 1 --suite midpoints --guard-steps 0.20 --corner ss --vdd 1.65 --temp -40 --work build/guard_cold

.PHONY: characterize
characterize:
	$(PYTHON) tests/characterize.py --pdk "$(PDK_LIB)" --ngspice "$(NGSPICE)"

.PHONY: cold-ab
cold-ab:
	$(PYTHON) tests/reproduce_cold.py --pdk "$(PDK_LIB)" --ngspice "$(NGSPICE)"

# External-reference (FRAC = 11) level map at three corners (including k=0 at cold!), and VEXT path leakage / on-resistance.
.PHONY: vext vext-leak
vext:
	$(SPICE) --columns 1 --suite vext --work build/vext_tt
	$(SPICE) --columns 1 --suite vext --corner ss --vdd 1.65 --temp -40 --vext-from-k 0 --work build/vext_cold
	$(SPICE) --columns 1 --suite vext --corner ff --vdd 1.98 --temp 110 --vext-gain 0.95 --work build/vext_hot
vext-leak:
	$(PYTHON) tests/vext_leak.py --pdk "$(PDK_LIB)" --ngspice "$(NGSPICE)"
power:
	$(PYTHON) tests/power.py --pdk "$(PDK_LIB)" --ngspice "$(NGSPICE)"
wide-supply:
	$(SPICE) --columns 1 --suite boundaries --corner ss --vdd 1.62 --temp -40 --work build/wide_cold_1p62
	$(SPICE) --columns 1 --suite boundaries --corner ff --vdd 1.98 --temp 110 --mhz 0.5 --work build/wide_hot_1p98
	$(SPICE) --columns 1 --suite midpoints --guard-steps 0.20 --corner ss --vdd 1.62 --temp -40 --work build/wide_guard_1p62
schematics:
	xschem/build.sh
	mkdir -p docs/schematics
	cp xschem/out/compare.png xschem/out/cim_cell.png xschem/out/vext_path.png docs/schematics/

# Physical layout generation & sign-off (gdsfactory 9.x + LibreLane v3 + Magic/KLayout/Netgen)
GF_PYTHON ?= build/venvs/gdsfactory/bin/python

.PHONY: layout-cells layout-column layout-array layout-ctrl layout-top layout-pex layout-all
layout-cells:
	$(GF_PYTHON) layout/gdsfactory/leaf_cells.py build/layout/cells
	$(GF_PYTHON) layout/bench_gdsfactory/compare_gf.py build/layout/cells
layout-column:
	$(GF_PYTHON) layout/gdsfactory/acim_column.py build/layout/col
	$(PYTHON) layout/verify_gds.py build/layout/col/acim_column.gds --cell acim_column --ref build/layout/col/ref_column.spice --work build/layout/col/v
layout-array:
	$(GF_PYTHON) layout/gdsfactory/acim_array.py build/layout/array
	$(PYTHON) layout/verify_gds.py build/layout/array/acim_array.gds --cell acim_array --ref build/layout/array/ref_array.spice --work build/layout/array/v
layout-ctrl:
	librelane --pdk sky130A --scl sky130_fd_sc_hd --run-tag run1 --overwrite librelane/acim_ctrl/config.yaml
layout-top:
	$(GF_PYTHON) layout/gdsfactory/cim8x4_top.py build/layout/top
	$(PYTHON) layout/verify_gds.py build/layout/top/sky130_miloudias_ip__cim8x4.gds --cell sky130_miloudias_ip__cim8x4 --ref build/layout/top/ref_top.spice --work build/layout/top/v --no-pex
	mkdir -p gds
	cp build/layout/top/sky130_miloudias_ip__cim8x4.gds gds/sky130_miloudias_ip__cim8x4.gds
layout-pex:
	$(PYTHON) layout/sim_column_pex.py build/layout/col/v/acim_column_pex.spice
	$(PYTHON) layout/sim_array_pex.py build/layout/array/v/acim_array_pex.spice
layout-pvt:
	$(PYTHON) layout/sim_pvt_pex.py --jobs 4
layout-all: layout-cells layout-column layout-array layout-ctrl layout-top layout-pex
