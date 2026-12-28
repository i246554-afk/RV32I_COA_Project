# Viva / demonstration guide

## 1. What changed from the original?

The original single-cycle design passed its supplied test when run in the correct directory. It was not missing every building block. The short hex file generated a readmemh warning, and launching the simulator from another directory could fail to open it. We organized the files, padded the ROM, parameterized its path, made reset deterministic for the PC/registers, blocked reset-time register and memory writes, and bounded the data-memory accesses. Branch selection is separated into a shared branch_decision module; decode still follows the instructor's encodings. The original Logisim circuit passed its supplied program but wider arithmetic tests exposed an incorrect 32-bit adder carry/bit path. The rebuilt Logisim main uses one flat register file with the original comparator-based write selection, independent read muxes, reset and x0 hardwired to zero, a four-section 32-bit adder, and aligned/range-checked memory wrappers. A 32-bit AND mask on the selected next PC clears bit 0, fixing an odd JALR target. The rebuilt circuit passes the extended execution traces. See LOGISIM_GUIDE.md for the circuit hierarchy and demonstration steps.

## 2. Original datapath signals

| Signal | Meaning |
|---|---|
| PCSel | 0: PC+4; 1: target |
| ImmSel | 000 I; 001 S; 010 B; 011 U; 100 J |
| RegWEn | register write enable |
| BrUn | unsigned comparison when 1 |
| Asel | 0 register operand A; 1 instruction PC |
| Bsel | 0 register operand B; 1 immediate |
| ALUSel | 0 ADD; 1 SUB; 2 SLL; 3 SLT; 4 SLTU; 5 XOR; 6 SRL; 7 SRA; 8 OR; 9 AND; A pass B |
| MemRW | 1 store; 0 read/no store |
| WBSel | 00 memory; 01 ALU; 10 PC+4 |

Trace an ADDI: read rs1, sign-extend I immediate, Bsel=1, ADD, select ALU, write rd. For LW: same address calculation, WBSel=00. SW: data from rs2 to memory, no register write. For BEQ: comparator checks equality; ALU adds branch instruction PC and immediate; PCSel=1 only when equal. For JAL/JALR: write that instruction's PC+4 (not the current fetch PC). JALR target = (rs1+imm)&~1.

## 3. Five stages, what each pipeline register contains

- IF: fetch instruction and decide next PC. IF/ID stores valid, PC, instruction and predicted next PC.
- ID: read registers and decode controls. ID/EX stores valid, PC, instruction, saved prediction, register values and indices, source-use flags, immediate, and control.
- EX: apply forwarding, compute ALU result/branch conditions, compare actual and saved next PC. EX/MEM stores PC, instruction, ALU result, forwarded store data, destination and MEM/WB controls.
- MEM: read/write RAM, select final write-back value. MEM/WB stores PC, instruction, destination, value and write-enable.
- WB: write an enabled, nonzero rd when the stage is valid.

**Why valid bits?** A bubble might still hold an old instruction's bits. Valid=0 means it can never update state. The flush invalidates IF/ID and ID/EX but older instructions complete.

## 4. Forwarding: exact example from hazards.S

```
addi x1,x0,5
addi x1,x1,2
add  x2,x1,x1
```

When ADD reaches EX, the newer x1=7 is in EX/MEM; the older x1=5 is in MEM/WB. Both operands must select 10 (EX/MEM priority). Result x2=14, not 10 or 12. A load's EX-stage ALU result is its address, not its loaded data, so it cannot be forwarded as the register value yet. A WB-to-ID read bypass deals with the register file writing and ID latching on one edge.

## 5. Load-use: exact example at 0x2C / 0x30

```
lw  x6,0(x5)       # loads 34 from RAM
add x7,x6,x6       # needs the load value immediately
```

The add sits in ID while lw is in EX. At cycle C13 (136 ns sampled in the plot), stall=1; PC=0x34 and ID=0x30. At C14 they are unchanged and EX is a bubble. LW moves to MEM. At C15 ADD enters EX and gets both operands from MEM/WB (forward_a=01, forward_b=01), producing 68. Load-to-store-data and load-to-branch similarly require one stall in this design. Source-use flags prevent false stalls when the apparent rs2 field is actually an immediate, and x0 is ignored.

## 6. Predictor: exact branch at 0x80

```
addi x15,x15,-1
bne  x15,x0,loop    # target PC 0x78, falls through to 0x84
```

BHT index = PC[5:2] = 0 for 0x80. Initially weak NT (01). The first taken loop iteration is incorrectly predicted (next PC 0x84 vs actual 0x78), so EX redirects and updates counter toward taken. Subsequent taken iterations are predicted correctly after the counter changes. Loop exit is not taken, so a taken prediction redirects once more. BHT aliases are possible because it contains only 16 counters and no tags. Direct JAL is predicted from its immediate; JALR uses forwarded rs1 in EX and clears bit 0.

On the actual waveform C37 shows EX PC 0x80, predicted 0x84, actual 0x78 and flush=1. Next cycle PC=0x78, ID/EX invalid. C42 and C45 demonstrate correct taken predictions; flush=0. The two invalid younger stages give a two-cycle penalty for each incorrect next PC.

## 7. Test evidence / demonstration order

1. In Logisim open main, reset simulation, step the original program, point out ALU, register file, control and PC.
2. Run original testbench and note final PC 0xCC and all checks passing.
3. Run ISA regression; show that all 37 handout instructions are exercised and that both dynamic and static pipelines retire the same sequence as the single-cycle model.
4. Run hazards regression. Show original program in programs/hazards.S, especially load-use and loop. Open hazards.vcd. Point to three stalls and three dynamic redirects. Show the two real timing plots.
5. Explain comparison: 48 retired instructions, 3 stalls, 3 redirects => 48+4+3+6=61 cycles. Static predictor uses 6 redirects => 67 cycles. Explain why clock-rate information is required for real speedup vs single cycle.
6. Show Git history and test logs. Be able to rebuild the ROM and run test script without assistance.

## 8. Likely viva questions

**Why is there no structural hazard between IF and MEM?** Separate instruction ROM and data RAM.

**Why are forwarding muxes before Asel/Bsel?** Register values are needed by branch comparison and store data as well as ALU operands. Immediate and PC selection occurs afterward.

**Why one cycle stall instead of two?** The load reaches MEM and its read result is captured by MEM/WB at the following edge. The dependent instruction can use that WB value in its EX stage after one bubble.

**Why use full next-PC comparison instead of just direction?** Taken can have the wrong target, especially an indirect JALR; comparing actual and predicted addresses corrects both errors.

**Why prevent a flush from cancelling EX/MEM?** The resolved instruction is older and must commit; wrong-path instructions are younger, in IF and ID.

**Which simulations were actually verified?** Icarus Verilog and Logisim's native simulation engine. ModelSim run.do is included for the lab's workflow, but its GUI was not available in the workspace. The PNGs show actual VCD samples, not fabricated screenshots.

**How much is implemented?** All 37 course-specified integer operations; no privileged traps/interrupts/FENCE/ECALL/EBREAK, no pipelined Logisim version, no cache/MMU/FPGA timing claim.

Recommended exercise: modify one constant in hazards.S using the assembler source, recompute the expected signature by hand, regenerate and rerun. Then draw the IF/ID/EX/MEM/WB sequence yourself. Follow the instructor's academic-integrity policy when submitting AI-assisted changes.
