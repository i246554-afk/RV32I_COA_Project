# Open ModelSim/Questa; cd to repository root; do run.do [original|original_pipeline|units|isa|hazards]
# Default is hazards. This is a GUI script, leaving waveforms open.
set suite hazards
if {$argc > 0} {set suite $1}
set top original_testbench
set defines "+define+MODELSIM"
switch -- $suite {
    original {}
    original_pipeline {append defines " +define+ORIGINAL_PIPELINE"}
    units {set top units_testbench}
    isa {set top pipeline_testbench}
    hazards {set top hazard_testbench}
    default {error "Unknown suite: $suite"}
}
file mkdir build
file mkdir results
if {![file exists build/modelsim_work]} {vlib build/modelsim_work}
vmap work build/modelsim_work
eval vlog -sv -work work $defines [glob rtl/*.v] [glob tb/*.v]
vsim -voptargs=+acc -onfinish stop work.$top
if {$suite eq "hazards"} {
    add wave sim:/$top/test/clk sim:/$top/test/reset
    add wave -radix hexadecimal sim:/$top/test/dy/pc sim:/$top/test/dy/if_id_pc sim:/$top/test/dy/id_ex_pc sim:/$top/test/dy/ex_mem_pc sim:/$top/test/dy/mem_wb_pc
    add wave sim:/$top/test/dy/stall sim:/$top/test/dy/flush sim:/$top/test/dy/forward_a sim:/$top/test/dy/forward_b
    add wave sim:/$top/test/dy/if_id_valid sim:/$top/test/dy/id_ex_valid sim:/$top/test/dy/ex_mem_valid sim:/$top/test/dy/mem_wb_valid
} else {
    add wave -r sim:/$top/*
}
run -all
wave zoom full
