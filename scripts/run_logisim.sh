#!/usr/bin/env bash
# Requires JDK 21 and Logisim-evolution 5.0.0 standalone all.jar.
# Optional ECJ_JAR allows compilation in environments with a JRE only.
set -euo pipefail
cd "$(dirname "$0")/.."
JAR=${LOGISIM_JAR:?Set LOGISIM_JAR to the absolute path of logisim-evolution-5.0.0-all.jar}
mkdir -p build/logisim results
if [[ -n "${ECJ_JAR:-}" ]]; then
    java -jar "$ECJ_JAR" -21 -cp "$JAR" -d build/logisim scripts/LogisimCheck.java
else
    javac -cp "$JAR" -d build/logisim scripts/LogisimCheck.java
fi
SEP=:
if [[ "$(uname)" == MINGW* || "$(uname)" == MSYS* ]]; then SEP=';'; fi
CIRC=logisim/RV32I_Processor_main_AHMED_JAVED_24I_6554.circ
run() { java -XX:-UsePerfData -cp "build/logisim${SEP}$JAR" LogisimCheck "$@"; }
run "$CIRC" | tee results/logisim-original.log
for suite in isa hazards; do
    python3 scripts/logisim_rom.py "$CIRC" "programs/$suite.hex" "build/logisim/$suite.circ"
    run "build/logisim/$suite.circ" "results/$suite-retire.txt" | tee "results/logisim-$suite.log"
done
