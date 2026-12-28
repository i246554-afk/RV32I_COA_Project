RV32I Single-Cycle Processor - Ahmed Javed (24I-6554)
EL-2012 Computer Organization Architecture Lab

LOGISIM
File: RV32I_Processor_main_AHMED_JAVED_24I_6554.circ
Open it in Logisim-evolution. The top circuit is "main".
The Instruction Memory ROM already contains the full 52-instruction
test program (same as program.hex).
1. Set Reset to 1, tick the Clock twice, then set Reset to 0.
2. Tick the Clock twice per instruction and read PC, Instruction,
   ALU_Result and WriteBack at the bottom-left.
Example (first instruction): PC = 00000000, Instruction = 00a00093,
ALU_Result = 0000000a, WriteBack = 0000000a  (addi x1, x0, 10).

VERILOG (ModelSim)
1. File > Change Directory, and pick this folder.
2. In the Transcript type: do run.do
   (or compile all .v files, then: vsim work.testbench, run -all)
Expected result: *** ALL TESTS PASSED ***

FILES
Logisim file     : RV32I_Processor_main_AHMED_JAVED_24I_6554.circ
Top-level module : rv32i_processsor.v (module rv32i_processor)
Testbench        : testbench.v
Test program     : program.hex (loaded by instruction_memory.v)
Run script       : run.do.txt (copy/rename to run.do if needed)
Other modules    : alu, branch_comparator, control_unit, data_memory,
                   immediate_generator, instruction_memory,
                   program_counter, register_file

TEST PROGRAM
52 instructions covering arithmetic, logical, shifts, compare,
load/store (byte, half, word), all six branches, JAL/JALR and
LUI/AUIPC. The program ends in an infinite loop at PC = 0x000000CC.
