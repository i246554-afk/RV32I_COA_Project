# RV32I Processor — Single-cycle + Five-stage Pipeline

**COA Lab (EL-2012), FAST NUCES Islamabad**  
Original project: Ahmed Javed (student ID 24i-6554).  
This repository extends the supplied student design, not a third-party processor core. The original archive is preserved in the first Git commit; subsequent changes were developed with AI assistance. Review, understand, test and disclose that assistance in accordance with the course's academic-integrity requirements before submission.

## Overview

Two independent processor top levels share the original ALU, immediate generator, comparator and control encoding specified in the course processor-design handout.

| Implementation | Top-level module | Purpose |
|---|---|---|
| Single-cycle Verilog | `rv32i_processor` | Base datapath and functional reference |
| Five-stage Verilog | `rv32i_pipeline` | IF, ID, EX, MEM, WB with data and control hazards handled |
| Single-cycle Logisim | `main` in the supplied, corrected circuit | Gate/block-level base design |

The design implements all **37 instructions listed in the course handout** (excluding FENCE, ECALL and EBREAK). It is a lab processor, not a complete privileged RISC-V platform.

| Class | Supported instructions |
|---|---|
| R-type | ADD, SUB, SLL, SLT, SLTU, XOR, SRL, SRA, OR, AND |
| I-type arithmetic | ADDI, SLTI, SLTIU, XORI, ORI, ANDI, SLLI, SRLI, SRAI |
| Loads | LB, LH, LW, LBU, LHU |
| Stores | SB, SH, SW |
| Branch | BEQ, BNE, BLT, BGE, BLTU, BGEU |
| Jump | JAL, JALR |
| Upper immediate | LUI, AUIPC |

### Architecture

The base design follows the handout: PC and PC+4, instruction ROM, register file, immediate generator, ALU, branch comparator, data RAM, next-PC and write-back control.

```mermaid
flowchart LR
    IF["IF: PC + IMEM + predictor"] --> A["IF/ID"]
    A --> ID["ID: decode + RF + immediate"]
    ID --> B["ID/EX"]
    B --> EX["EX: forward + ALU + branch"]
    EX --> C["EX/MEM"]
    C --> MEM["MEM: data memory"]
    MEM --> D["MEM/WB"]
    D --> WB["WB: register write"]
    D -->|WB-to-EX| EX
    C -->|EX/MEM-to-EX| EX
    WB -->|WB-to-ID bypass| ID
    EX -->|actual next PC on mismatch| IF
    EX -->|invalidate younger stages| A
    EX -->|invalidate or bubble| B
```

Pipeline registers carry instruction validity and the data/control needed in subsequent stages. Invalid stages cannot write a register, write memory, update the predictor, or redirect the PC. For cycle-by-cycle values, see the VCDs and annotated timing plots in `results/`.

### Bonus tasks

1. **Five-stage pipeline:** separate instruction and data memories prevent instruction/data structural conflicts. IF/ID, ID/EX, EX/MEM and MEM/WB registers advance on rising edges. MEM and WB continue during a front-end stall or redirect.
2. **Forwarding unit:** selector codes 00 = ID/EX value, 10 = newer EX/MEM result (including PC+4 for jumps), 01 = MEM/WB write-back data. Applied to both source registers before the ALU muxes, branch comparison and store-data path. x0 is never forwarded; a load in EX/MEM is not treated as ready. WB-to-ID bypass covers a read and write on the same edge.
3. **Hazard detection:** if a valid load in EX has a nonzero destination used by a valid ID instruction, hold PC and IF/ID for one edge and invalidate ID/EX. Real source-usage decoding avoids mistaking immediate bits for rs2.
4. **Branch prediction:** a 16-entry, direct-mapped **two-bit saturating-counter BHT**, indexed with PC[5:2]. Reset = weak not taken (01); counter MSB predicts conditional direction. Update on valid resolved conditional branches only. Direct JAL predicts its immediate target; JALR predicts fall-through until EX has the forwarded base and can clear bit 0. The exact predicted next PC travels with each instruction. An incorrect next PC redirects fetch and kills both younger instructions; redirect takes priority over stall. Parameter `DYNAMIC_PREDICTOR=0` provides an always-not-taken conditional baseline (same JAL/JALR policy).

| Counter | Prediction | Taken update | Not-taken update |
|---|---|---|---|
| 00 | Strong NT | 01 | 00 |
| 01 | Weak NT | 10 | 00 |
| 10 | Weak T | 11 | 01 |
| 11 | Strong T | 11 | 10 |

## Files

```
rtl/                      shared units and both CPU top levels
tb/                       original, ISA, hazard and unit testbenches
programs/                 assembly, ROM hex and hand-expected signatures
logisim/                  corrected original .circ and unit vectors
scripts/                  simulation, ROM generator, Logisim checker, VCD plots
results/                  real test logs, VCDs, trace text and timing plots
docs/                     design details, viva guide, original README/run notes
run.do                    ModelSim/Questa GUI run script
.github/workflows/        automatic Icarus regression on push/PR
```

## Execute in Icarus Verilog (verified)

Install Icarus Verilog (iverilog + vvp) and Bash (on Windows use Git Bash or WSL). Change directory to the **repository root**, not `rtl/`, so relative ROM paths resolve.

```bash
bash scripts/run_tests.sh
```

Or run a particular test manually:

```bash
iverilog -g2012 -s hazard_testbench -o hazards.vvp rtl/*.v tb/*.v
vvp hazards.vvp
```

The script runs five self-checking tests. It exits nonzero on a failed assertion and writes `results/*.log` and VCDs. The checked-in machine-code images are already built; Python 3 is only required if you want to regenerate the two new programs.

```bash
python scripts/build_programs.py
```

### ModelSim or Questa (provided, not tested in this environment)

1. Extract or clone this repository.
2. Open ModelSim/Questa. Use File > Change Directory (or `cd` in Transcript) to select the repository root.
3. Type one of the following in Transcript:

```tcl
do run.do original
do run.do original_pipeline
do run.do units
do run.do isa
do run.do hazards
```

Default `do run.do` selects hazards. The script compiles as SystemVerilog for testbench assertions, includes internal signals in the GUI wave window, then runs to completion. RTL itself is written in Verilog style. If re-running after a previous simulation, use `quit -sim` first. See the verified Icarus results if ModelSim version-specific command behavior differs. No fake ModelSim screenshots are included.

### View simulation waveforms

Open `results/hazards.vcd` or `results/isa.vcd` in GTKWave (File > Open New Tab). In the hierarchy choose `hazard_testbench.test.dy` for dynamic prediction, `st` for static prediction, or `sc` for single-cycle. Add `clk`, `pc`, stage PCs and valid bits, `stall`, `flush`, `forward_a`, `forward_b`, `actual_next_pc`, and `id_ex_pred`.

![Load-use and forwarding timing (actual simulated values)](results/load_use_waveform.png)

![Branch-prediction timing (actual simulated values)](results/branch_waveform.png)

These images are plots of sampled VCD values, not GUI screenshots. To regenerate them: `python scripts/plot_waveforms.py` (requires matplotlib).

### Logisim-evolution 5.0.0 (verified)

Open `logisim/RV32I_Processor_main_AHMED_JAVED_24I_6554.circ` in Logisim-evolution 5.0.0. The main circuit has a left-to-right datapath with all 34 top-level signal nets routed as visible wires (no tunnels in main), including control, clock, reset, and feedback paths. Live output pins PC, Instruction, ALU_Result and WriteBack are tapped directly from their respective buses. The original first 52 ROM words are unchanged, with NOP padding to 256 words to match Verilog. Use **Simulate > Reset Simulation** for a fresh simulation; assert Reset, tick the clock twice, deassert Reset, then tick twice per instruction. First instruction: PC=0, Instruction=00a00093, ALU_Result=10, WriteBack=10. End PC=0xCC. Reset clears the PC and all writable registers, blocks memory writes and preserves RAM. Reset Simulation starts a fresh simulation. The logic-level circuit is single cycle; pipelining, forwarding, hazard detection and branch prediction are implemented in Verilog only.

**Rebuilt circuit:** `Register_File` is again a single, flat circuit: all 31 writable registers and the hardwired x0 are visible together. It retains the original per-register equality comparator and write-enable AND, with two independent read-multiplexer paths, and adds a reset input. Each final read mux selects four intermediate outputs directly, replacing the original unnecessary zero-extension and eight-way final mux. `Adder_32bit` contains four eight-bit ripple-carry blocks, correcting an error in the original adder that appeared on additional arithmetic vectors. The memory wrappers reject invalid or misaligned accesses. The original working ALU, branch comparator, immediate generator and memory-core logic are retained where possible. The register file and other internal subcircuits use labeled tunnels where useful. The four separate register-bank subcircuits from an earlier revision have been removed. See [the Logisim walkthrough](docs/LOGISIM_GUIDE.md) and the native circuit diagrams in [results/logisim_views](results/logisim_views/).

![Rebuilt register-file diagram](results/logisim_views/Register_File.png)

To reproduce the headless circuit-engine checks, run the Verilog tests first to create reference traces. Install Java 21 JDK, obtain the official Logisim-evolution 5.0.0 standalone all.jar, and set its absolute path:

```bash
LOGISIM_JAR=/path/to/logisim-evolution-5.0.0-all.jar bash scripts/run_logisim.sh
```

This checks the actual circuit (not an HDL replacement), including the handout's ALU, comparator, immediate, register-file, RAM and PC behavior and full-program execution. The script makes temporary copies of the circuit with new ROM contents only, comparing PC, instruction, ALU and active write-back values to a single-cycle HDL trace. Nothing replaces the main supplied circuit's original ROM.

## Results observed

Executed using Icarus Verilog 11.0 and Logisim-evolution 5.0.0. Full logs and raw VCDs are committed. All the tests below passed.

| Test | Checks |
|---|---|
| Original Verilog single-cycle | 32 final registers, 3 RAM words, intermediate SUB, terminal PC |
| Original Verilog pipeline | 32 final registers, 3 RAM words, terminal PC |
| Units | Forwarding priority, load exclusion, true operand-use stall, x0, invalid stages, predictor saturation, jump prediction |
| ISA suite | 52 independent expected memory signatures covering all 37 named instructions including both outcomes of all six branches, wrong-path stores, odd JALR target; both pipelines match 119 architectural retirements, all 32 registers and all 4096 RAM bytes |
| Hazard suite | 9 signatures, exact 3 load-use stalls in both pipelines, no false immediate/x0 hazard, explicit hold/bubble and redirect checks; matches 48 architectural retirements, all 32 registers and 4096 RAM bytes |
| Logisim | 130 add/subtract cases; 189 ALU vectors, all half/full-adder truth-table combinations; 4 comparator and 6 immediate vectors; 156 control combinations; 128 memory-guard cases, 6 invalid fetches; 256 ROM words per image; 1,024 register read-address pairs; data-memory and PC checks; original terminal PC reached, plus 119 and 48 extended executed-instruction traces match HDL |

Cycle counts are from first active clock edge through first retirement of the terminal loop's JAL. The single-cycle top retires one instruction per edge; do **not** compare real execution time without actual synthesis and clock-period measurements.

| Program | Retired instructions | Single-cycle cycles | Static cycles | Dynamic cycles | Load-use stalls (each pipeline) | Static / dynamic conditional misses |
|---|---:|---:|---:|---:|---:|---:|
| ISA | 119 | 119 | 145 | 145 | 8 | 6 / 6 |
| Hazards | 48 | 48 | 67 | 61 | 3 | 6 / 3 |

For hazards: 48 + 4 fill/drain + 3 stalls + 2×3 redirects = 61 dynamic cycles. Conditional prediction accuracy is 4/7 (57.1%) dynamic vs 1/7 (14.3%) static for this directed short program; this is not a general workload performance claim. The dynamic mode saved six cycles relative to static prediction (about 9.0%). The ISA suite has one extra redirect for JALR, for seven redirects total.

## Scope and limitations

- 32-bit register/PC, 256-word (1 KiB) Verilog instruction ROM, 4 KiB little-endian byte-addressed data memory; Logisim original physical ROM has 1024 words, but the rebuilt instruction-memory wrapper exposes only 256 aligned words.
- Naturally aligned, in-range data accesses only. Out-of-range/misaligned loads return zero and stores are suppressed in both implementations; there is no exception/trap subsystem. Out-of-range/unaligned instruction fetch returns NOP in both implementations. Only valid word-aligned instruction targets are in scope (JALR clears bit 0).
- Register file and PC reset in both implementations; RAM starts at zero in a fresh simulation and persists across processor reset (reset blocks writes). Use a new simulation to clear RAM. No exceptions, interrupts, CSR, M extension, compressed instructions, MMU, or caches.
- Harvard-style asynchronous local memory; no wait states. This is RTL/logic simulation, not a physical synthesis timing or FPGA deployment claim. The BHT has no tags, so addresses can alias; static and dynamic use the same direct jump handling.
- Only simulated legal, course-specified instructions are a correctness guarantee. Untested ModelSim version behavior and instructor's private repository access must be checked locally.

## GitHub submission checklist

The ZIP contains the complete local Git repository including its `.git` directory and real development commits (no invented old dates or authorship). The initial commit preserves the uploaded project; new commits identify AI-assisted work. Do not create a new Git history if using this repository.

1. Unzip and open Git Bash in the `RV32I_COA_Project` directory. Run `git status` and `git log --oneline` to confirm the history.
2. Create an **empty private GitHub repository** named e.g. `RV32I_COA_Project` (do not initialize it with a README or license).
3. On your computer, authenticate using GitHub CLI / Git Credential Manager. Either:

```bash
gh auth login
gh repo create RV32I_COA_Project --private --source=. --remote=origin --push
```

or, after creating the empty repository via GitHub's website, use the actual URL:

```bash
git remote add origin https://github.com/YOUR_USERNAME/RV32I_COA_Project.git
git push -u origin main
```

Do **one** of the two methods, not both. If a remote already exists, inspect `git remote -v` first.

4. In the repository Settings > Collaborators, invite the instructor's actual GitHub username/email. Confirm acceptance or ask the instructor to verify access. Do not make the repository public unless course policy expressly permits it.
5. Check the GitHub Files and Commits tabs, and the Actions result. Verify the instructor can open the private link. Copy that exact GitHub link into the assignment's private comment.
6. Before submitting, reproduce the tests and be ready to explain the code. Read [the viva guide](docs/VIVA_GUIDE.md). Follow the course's policy on disclosing assistance; do not submit code you cannot explain.

Repository not yet published from this workspace; there is no authenticated GitHub account available here.
