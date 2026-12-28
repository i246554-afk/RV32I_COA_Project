#!/usr/bin/env python3
"""Small deterministic assembler for the two directed test programs (no dependencies).
The signature values are explicit hand-calculated expectations, not simulated outputs.
Run from the repository root: python scripts/build_programs.py
"""
from pathlib import Path
R = dict(add=(0,0), sub=(0,32), sll=(1,0), slt=(2,0), sltu=(3,0),
         xor=(4,0), srl=(5,0), sra=(5,32), or_=(6,0), and_=(7,0))
I = dict(addi=0, slli=1, slti=2, sltiu=3, xori=4, srli=5, srai=5, ori=6, andi=7)
L = dict(lb=0, lh=1, lw=2, lbu=4, lhu=5)
S = dict(sb=0, sh=1, sw=2)
B = dict(beq=0, bne=1, blt=4, bge=5, bltu=6, bgeu=7)
class Program:
    def __init__(self):
        self.lines = []
        self.labels = {}
        self.expected = {}
        self.sig = 256
    @property
    def pc(self): return 4*len(self.lines)
    def label(self, name): self.labels[name] = self.pc
    def emit(self, op, *args): self.lines.append((op, args))
    def check(self, reg, value, description):
        self.emit("sw", reg, self.sig, 0)
        self.expected[self.sig] = (value & 0xffffffff, description)
        self.sig += 4
    def encode(self, op, args, pc):
        if op in R:
            d,a,b = args; f,g = R[op]
            return g<<25|b<<20|a<<15|f<<12|d<<7|0x33, f"{op.rstrip('_')} x{d}, x{a}, x{b}"
        if op in I:
            d,a,v = args
            imm = v | (0x400 if op == "srai" else 0)
            return (imm&4095)<<20|a<<15|I[op]<<12|d<<7|0x13, f"{op} x{d}, x{a}, {v}"
        if op in L or op=="jalr":
            d,v,a = args; f = L.get(op,0)
            return (v&4095)<<20|a<<15|f<<12|d<<7|(0x67 if op=="jalr" else 3), f"{op} x{d}, {v}(x{a})"
        if op in S:
            b,v,a=args; v&=4095
            return (v>>5)<<25|b<<20|a<<15|S[op]<<12|(v&31)<<7|0x23, f"{op} x{b}, {args[1]}(x{a})"
        if op in B:
            a,b,label=args; v=(self.labels[label]-pc)&8191
            return ((v>>12)&1)<<31|((v>>5)&63)<<25|b<<20|a<<15|B[op]<<12|((v>>1)&15)<<8|((v>>11)&1)<<7|0x63, f"{op} x{a}, x{b}, {label}"
        if op=="jal":
            d,label=args; v=(self.labels[label]-pc)&0x1fffff
            return ((v>>20)&1)<<31|((v>>1)&1023)<<21|((v>>11)&1)<<20|((v>>12)&255)<<12|d<<7|0x6f, f"jal x{d}, {label}"
        if op in ("lui","auipc"):
            d,v=args
            return v<<12|d<<7|(0x37 if op=="lui" else 0x17), f"{op} x{d}, 0x{v:x}"
        if op=="addr":
            d,label,add=args; return self.encode("addi",(d,0,self.labels[label]+add),pc)
        raise ValueError(op)
    def save(self,name):
        assert len(self.lines) <= 256
        words=[]; asm=[".text", ".globl _start", "_start:"]
        for i,(op,args) in enumerate(self.lines):
            pc=i*4
            for label,address in self.labels.items():
                if address==pc: asm.append(label+":")
            w,s=self.encode(op,args,pc); words.append(f"{w:08x}")
            asm.append(f"    {s:<36} # {pc:03x}: {w:08x}")
        Path(f"programs/{name}.S").write_text("\n".join(asm)+"\n")
        Path(f"programs/{name}.hex").write_text("\n".join(words+["00000013"]*(256-len(words)))+"\n")
        # expected file has address, value; comments are human-readable.
        Path(f"programs/{name}.expected").write_text("".join(f"{a:03x} {v:08x} # {s}\n" for a,(v,s) in self.expected.items()))
        print(f"{name}: {len(words)} instructions; terminal PC = 0x{self.labels['done']:x}; {len(self.expected)} signatures")

p=Program(); e=p.emit; c=p.check
e("addi",1,0,-16); e("addi",2,0,3); e("addi",3,0,7)
for op,a,b,v in [
    ("add",2,3,10),("sub",2,3,-4),("sll",3,2,56),
    ("slt",1,2,1),("sltu",1,2,0),("xor",2,3,4),
    ("srl",1,2,0x1ffffffe),("sra",1,2,-2),("or_",2,3,7),("and_",2,3,3)]:
    e(op,4,a,b); c(4,v,op)
for op,a,b,v in [
    ("addi",3,-9,-2),("slli",3,4,112),("slti",1,-1,1),
    ("sltiu",2,-1,1),("xori",3,-1,-8),("srli",1,3,0x1ffffffe),
    ("srai",1,3,-2),("ori",2,8,11),("andi",1,15,0)]:
    e(op,4,a,b); c(4,v,op)
e("lui",4,0x12345); c(4,0x12345000,"LUI")
pc=p.pc; e("auipc",4,1); c(4,pc+4096,"AUIPC uses instruction PC")
# byte/half/word layout: DEADBEEF -> DEADAAEF, then 8001AAEF
e("lui",5,0xdeadc); e("addi",5,5,-273); e("sw",5,20,0)
e("lw",4,20,0); c(4,0xdeadbeef,"SW/LW")
e("lb",4,20,0); c(4,-17,"LB sign extension")
e("lbu",4,20,0); c(4,239,"LBU zero extension")
e("lh",4,20,0); c(4,0xffffbeef,"LH sign extension")
e("addi",5,0,170); e("sb",5,21,0); e("lw",4,20,0); c(4,0xdeadaaef,"SB preserves other lanes")
e("lui",5,8); e("addi",5,5,1); e("sh",5,22,0)
e("lh",4,22,0); c(4,0xffff8001,"SH/LH upper half")
e("lhu",4,22,0); c(4,0x8001,"LHU")
e("lw",4,20,0); c(4,0x8001aaef,"little endian word")
# All six conditional branches: taken AND not taken. Wrong-path writes in both younger slots.
for i,(op,a,b,na,nb) in enumerate([
    ("beq",2,2,2,3),("bne",2,3,2,2),("blt",1,2,2,1),
    ("bge",2,1,1,2),("bltu",2,1,1,2),("bgeu",1,2,2,1)]):
    e("addi",6,0,0); e(op,a,b,f"taken{i}")
    e("addi",6,0,99); e("sw",3,32+i*4,0)
    p.label(f"taken{i}"); c(6,0,f"{op} taken flush")
    e(op,na,nb,f"bad{i}"); e("addi",6,0,1); e("jal",0,f"not_taken{i}")
    p.label(f"bad{i}"); e("addi",6,0,99)
    p.label(f"not_taken{i}"); c(6,1,f"{op} not taken")
    p.expected[32+i*4]=(0,"wrong-path store must not commit")
# Jump link data and target; JALR uses freshly produced odd target and clears bit 0.
pc=p.pc; e("jal",7,"jal_target"); e("sw",3,64,0); e("addi",6,0,99)
p.label("jal_target"); c(7,pc+4,"JAL link")
e("addr",8,"jalr_target",1); pc=p.pc; e("jalr",9,0,8)
e("sw",3,68,0); e("addi",6,0,99)
p.label("jalr_target"); c(9,pc+4,"JALR link and target bit 0 clear")
p.expected[64]=(0,"JAL wrong-path store"); p.expected[68]=(0,"JALR wrong-path store")
e("addi",0,0,42); c(0,0,"x0 hardwired")
p.label("done"); e("jal",0,"done"); p.save("isa")

# Targeted dependencies + one repeatedly taken backward branch.
p=Program(); e=p.emit; c=p.check
e("addi",1,0,5); e("addi",1,1,2); e("add",2,1,1); c(2,14,"newest EX/MEM wins over MEM/WB")
e("addi",3,0,20); e("addi",31,0,1); e("addi",31,0,2); e("add",4,3,2); c(4,34,"WB-to-ID bypass")
e("addi",5,0,80); e("sw",4,0,5) # forwarded base
e("lw",6,0,5); e("add",7,6,6); c(7,68,"one load-use stall, both operands")
e("lw",8,0,5); e("sw",8,4,5); c(8,34,"load to store data interlock")
e("lw",9,4,5); e("beq",9,4,"load_branch_ok"); e("sw",2,72,0); e("addi",10,0,99)
p.label("load_branch_ok"); c(10,0,"load-to-branch stall and flush")
p.expected[72]=(0,"wrong-path store")
e("lw",12,0,5); e("addi",13,0,12); c(13,12,"no false rs2 hazard from immediate bits")
e("lw",0,0,5); e("add",14,0,0); c(14,0,"load to x0 never stalls")
e("addi",15,0,6); e("addi",16,0,0)
p.label("loop"); e("addi",16,16,1); e("addi",15,15,-1); e("bne",15,0,"loop")
c(16,6,"loop counter")
p.label("done"); e("jal",0,"done"); p.save("hazards")
