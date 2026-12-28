#!/usr/bin/env bash
# Reproducible Icarus Verilog regression (bash / Git Bash / WSL).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build results
IVERILOG=${IVERILOG:-iverilog}
VVP=${VVP:-vvp}
run() {
    local name=$1 top=$2
    shift 2
    "$IVERILOG" -g2012 -s "$top" "$@" -o "build/$name.vvp" rtl/*.v tb/*.v
    "$VVP" "build/$name.vvp" | tee "results/$name.log"
}
run original original_testbench
run original_pipeline original_testbench -DORIGINAL_PIPELINE
run units units_testbench
run isa pipeline_testbench
run hazards hazard_testbench
echo "All five Verilog regressions passed."
