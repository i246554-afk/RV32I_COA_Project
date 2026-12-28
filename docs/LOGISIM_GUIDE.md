# Rebuilt Logisim circuit — demonstration guide

## Open and navigate
1. Open `logisim/RV32I_Processor_main_AHMED_JAVED_24I_6554.circ` with Logisim-evolution 5.0.0.
2. Select `main` in the left project tree. The diagram groups instruction fetch, decode, execute, data memory and write-back. All main-circuit nets are physical wires, including the control signals and the PC/write-back feedback. A dot at a crossing indicates an electrical junction; crossing wires without a dot are separate. Internal subcircuits still use labeled tunnels where useful.
3. Select `Register_File` to view all 32 register addresses together in a single circuit, with the original per-register comparator and AND write logic. The read paths are below the register rows. There are no register-bank subcircuits.
4. Select `Adder_32bit` to inspect the four eight-bit sections; open `Adder_8bit` to follow eight full adders. `Data_Memory`, `Instruction_Memory`, and `Memory_Access_Check` expose address guards; the respective memory cores retain the original working memory logic.

## Register file
- 32 architectural register addresses; x0 is a constant zero, x1–x31 are writable 32-bit registers.
- For each stored register xN, a 5-bit comparator checks AddrD == N; an AND gate combines equality with RegWEn. When enabled, the rising clock edge writes DataD to that register. x0 never changes.
- For each read port the low three address bits select one output from each of four 8-to-1 muxes. The high two bits choose the correct output through a 4-to-1 mux; this is only a read-selection tree, not separate register-bank circuits.
- `AddrA` and `AddrB` independently select the two asynchronous read ports `DataA` and `DataB`.
- Reset clears the 31 stored registers.
- To test in the standalone Register_File view: use the poke tool to set Reset=1, then 0, CLK=0, AddrD=5, DataD=0x12345678, RegWEn=1. Set CLK=1, then 0. Set AddrA=5 and AddrB=0; expect DataA=12345678 and DataB=00000000. Set RegWEn=0 before any additional rising edge unless deliberately writing.

## Adder
The original 32-bit adder produced a wrong result on some additional bit patterns. The replacement connects four eight-bit ripple-carry sections. In the existing ALU interface, `Cin` is the subtraction-mode control: 0 for A+B; 1 for A+~B+1 = A−B. Carry-out on subtraction represents no borrow. The checker tests both result and carry.

## Run the processor
1. Select main; use Simulate > Reset Simulation.
2. Assert RESET and keep it asserted for a clock cycle; release it. Reset clears PC/registers and suppresses RAM writes; use a fresh simulation for zeroed RAM.
3. With the original ROM, PC=00000000, Instruction=00a00093, ALU_Result=0000000a, WriteBack=0000000a.
4. Advance two half-ticks per instruction using the simulation clock controls, or use the poke tool to toggle CLK low/high if stepping the input manually. Inspect the four directly wired live values beside their associated main-datapath buses.
5. The supplied original program eventually loops at PC=000000cc.

## Verification
The actual Logisim-evolution 5.0.0 simulation engine passed the original program, 119 ISA-suite and 48 hazard-suite executed-instruction comparisons with HDL, 130 arithmetic cases, 189 ALU vectors, 156 control combinations, 1024 independent register read-address pairs and memory checks. See `results/logisim-*.log` and `results/logisim_views/`. These directed tests are not exhaustive ISA proof.

The Logisim design is **single-cycle**. The four bonus features (pipeline, forwarding, hazard detection, branch prediction) are implemented and tested in the Verilog project, not added to Logisim. The native PNGs show the schematic layout; they are not fabricated waveform screenshots.
