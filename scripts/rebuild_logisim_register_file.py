#!/usr/bin/env python3
"""Rebuild the Logisim main datapath, four register banks, adder and memory guards.
Usage: python scripts/rebuild_logisim_register_file.py previous.circ updated.circ
Requires the student circuit version with regsiter32_file (before this rebuild).
"""
import sys
from pathlib import Path
import xml.etree.ElementTree as E

source,destination=map(Path,sys.argv[1:])
tree=E.parse(source); root=tree.getroot()
def attr(parent,name,val): E.SubElement(parent,"a",{"name":name,"val":str(val)})
def loc(x,y): return f"({x},{y})"
def comp(c,lib,name,x,y,**attrs):
    e=E.SubElement(c,"comp",{"lib":str(lib),"loc":loc(x,y),"name":name} if lib is not None else {"loc":loc(x,y),"name":name})
    for k,v in attrs.items(): attr(e,k,v)
    return e
def wire(c,x1,y1,x2,y2):
    if (x1,y1)!=(x2,y2): E.SubElement(c,"wire",{"from":loc(x1,y1),"to":loc(x2,y2)})
def text(c,x,y,label,size=14,bold=False):
    comp(c,9,"Text",x,y,text=label,font=f"SansSerif {'bold' if bold else 'plain'} {size}",halign="left")
def tun(c,x,y,label,width=1,facing="east",font=10):
    return comp(c,0,"Tunnel",x,y,label=label,width=width,facing=facing,labelfont=f"SansSerif plain {font}")
def input_pin(c,x,y,label,width):
    comp(c,0,"Pin",x,y,appearance="classic",label=label,width=width,radix="16" if width==32 else "2")
    wire(c,x,y,x+40,y); tun(c,x+40,y,label,width,"west",12)
def output_pin(c,x,y,label,width):
    comp(c,0,"Pin",x,y,appearance="classic",label=label,width=width,type="output",facing="west",radix="16" if width==32 else "2")
    wire(c,x-40,y,x,y); tun(c,x-40,y,label,width,"east",12)
def circuit(name):
    c=E.Element("circuit",{"name":name})
    attr(c,"appearance","logisim_evolution");attr(c,"circuit",name)
    attr(c,"circuitnamedboxfixedsize","true");attr(c,"simulationFrequency","1.0")
    return c
def split(c,x,y,label,low,hi):
    # east-facing splitter: input at (x,y), low at x+20,y-20, high at x+20,y-10
    tun(c,x-50,y,label,5,"east",12); wire(c,x-50,y,x,y)
    comp(c,0,"Splitter",x,y,incoming="5",fanout="2",bit0="0",bit1="0",bit2="0",bit3="1",bit4="1")
    for j,(out,width) in enumerate(((low,3),(hi,2))):
        oy=y-20+j*10
        target_y=y-40 if j==0 else y+10
        wire(c,x+20,oy,x+40,oy)
        wire(c,x+40,oy,x+40,target_y)
        wire(c,x+40,target_y,x+80,target_y)
        tun(c,x+80,target_y,out,width,"west",11)
def decoder(c,x,y,width,select,enable,outputs):
    comp(c,2,"Decoder",x,y,select=width,enable="true",facing="east")
    # Select and enable pins at x,y and x-10,y.
    tun(c,x,y+50,select,width,"north",12); wire(c,x,y,x,y+50)
    tun(c,x-90,y,enable,1,"east",12); wire(c,x-90,y,x-10,y)
    count=2**width
    # Spread decoder lines to labeled tunnels via endpoints on independent rows.
    for i,label in enumerate(outputs):
        sx=x+20; sy=y-10*count+i*10
        ex=x+140; ey=y-10*count+i*30
        bend=x+30+(count-i)*10
        wire(c,sx,sy,bend,sy)
        wire(c,bend,sy,bend,ey)
        wire(c,bend,ey,ex,ey)
        tun(c,ex,ey,label,1,"west",11)
def mux(c,x,y,select_width,select,names,out,width=32,out_x=None):
    comp(c,2,"Multiplexer",x,y,select=select_width,width=width)
    count=2**select_width
    for i,label in enumerate(names):
        yy=y-count//2*10+i*10
        ty=y-count//2*30+i*30
        bend=x-60-20*min(i,count-i-1)
        tun(c,x-210,ty,label,width,"east",11)
        wire(c,x-210,ty,bend,ty)
        wire(c,bend,ty,bend,yy)
        wire(c,bend,yy,x-40,yy)
    yy=y+count//2*10
    tun(c,x-20,yy+50,select,select_width,"north",12)
    wire(c,x-20,yy,x-20,yy+50)
    if out_x is None:
        tun(c,x+60,y,out,width,"west",12)
        wire(c,x,y,x+60,y)
    else:
        comp(c,0,"Pin",out_x,y,appearance="classic",label=out,width=width,type="output",facing="west",radix="16")
        wire(c,x,y,out_x,y)
def bank(num):
    start=num*8
    c=circuit(f"Register_Bank_{start}_{start+7}")
    text(c,60,40,f"REGISTER BANK {num}   |   x{start} - x{start+7}",20,True)
    text(c,60,75,"Inputs / shared buses",14,True)
    for i,(label,width) in enumerate([("RowA",3),("RowB",3),("RowD",3),("DataD",32),("BankWEn",1),("CLK",1),("Reset",1)]):
        input_pin(c,80,110+i*40,label,width)
    text(c,280,75,"Write decoder (3 to 8)",14,True)
    decoder(c,400,250,3,"RowD","BankWEn",[f"WE{i}" for i in range(8)])
    text(c,670,75,"Registers (32-bit)",14,True)
    # A straightforward 2-column by 4-row register arrangement. The shared buses
    # and enables are explicitly labelled at every register; output goes to both muxes.
    for i in range(8):
        rx=760+(i//4)*340; ry=120+(i%4)*155
        name=f"x{start+i}"
        if start+i==0:
            text(c,rx,ry-10,"x0: hardwired zero",13,True)
            comp(c,0,"Constant",rx+60,ry+30,width=32,value="0x0")
            wire(c,rx+60,ry+30,rx+110,ry+30)
            tun(c,rx+110,ry+30,name,32,"west",12)
            text(c,rx,ry+75,"WE0 intentionally unused",11)
        else:
            comp(c,5,"Register",rx,ry,appearance="logisim_evolution",width=32,label=name,labelfont="SansSerif bold 13")
            for y,l,w in [(ry+30,"DataD",32),(ry+50,f"WE{i}",1),(ry+70,"CLK",1)]:
                tun(c,rx-70,y,l,w,"east",11);wire(c,rx-70,y,rx,y)
            tun(c,rx+30,ry+110,"Reset",1,"north",10);wire(c,rx+30,ry+90,rx+30,ry+110)
            tun(c,rx+110,ry+30,name,32,"west",12);wire(c,rx+60,ry+30,rx+110,ry+30)
    text(c,1410,75,"Read multiplexers (8 to 1)",14,True)
    names=[f"x{i}" for i in range(start,start+8)]
    mux(c,1650,240,3,"RowA",names,"DataA",out_x=1770)
    mux(c,1650,560,3,"RowB",names,"DataB",out_x=1770)
    text(c,1420,740,"Two independent asynchronous reads",12)
    text(c,70,790,"Rising-edge write when BankWEn and RowD select a register. Reset clears all stored registers.",12)
    return c
old=root.find("circuit[@name='regsiter32_file']")
if old is None: raise ValueError("Expected pre-rebuild regsiter32_file")
rf=circuit("Register_File")
text(rf,60,40,"REGISTER FILE  |  32 x 32 bits",20,True)
text(rf,60,80,"Inputs",14,True)
for i,(label,width) in enumerate([("AddrA",5),("AddrB",5),("AddrD",5),("DataD",32),("RegWEn",1),("CLK",1),("Reset",1)]):
    input_pin(rf,80,120+i*40,label,width)
text(rf,300,80,"Split addresses: row [2:0], bank [4:3]",14,True)
for i,(a,low,hi) in enumerate([("AddrA","RowA","BankA"),("AddrB","RowB","BankB"),("AddrD","RowD","BankD")]):
    split(rf,410,140+i*80,a,low,hi)
text(rf,300,370,"Bank write-select (2 to 4)",14,True)
decoder(rf,430,480,2,"BankD","RegWEn",[f"BankWE{i}" for i in range(4)])
text(rf,750,80,"Four register banks",14,True)
for i in range(4):
    # child symbol width fixed 220, with input/output order inferred from labeled pin y positions
    x=980; y=120+i*190
    comp(rf,None,f"Register_Bank_{8*i}_{8*i+7}",x,y)
    for j,(label,width) in enumerate([("RowA",3),("RowB",3),("RowD",3),("DataD",32),(f"BankWE{i}",1),("CLK",1),("Reset",1)]):
        tun(rf,x-280,y+20*j,label,width,"east",11)
        wire(rf,x-280,y+20*j,x-220,y+20*j)
    for j,(label,width) in enumerate([(f"A{i}",32),(f"B{i}",32)]):
        wire(rf,x,y+20*j,x+60,y+20*j)
        tun(rf,x+60,y+20*j,label,width,"west",11)
text(rf,1210,80,"Read bank selection (4 to 1)",14,True)
mux(rf,1450,220,2,"BankA",[f"A{i}" for i in range(4)],"DataA",out_x=1570)
mux(rf,1450,460,2,"BankB",[f"B{i}" for i in range(4)],"DataB",out_x=1570)
text(rf,70,660,"Write: AddrD selects one bank + one row.",12)
text(rf,70,685,"Read: both ports select independently.",12)
text(rf,70,710,"x0 = 0; Reset clears x1-x31.",12)
index=list(root).index(old);root.remove(old);root.insert(index,rf)
for i in range(4):root.insert(index+i+1,bank(i))
# Replace misspelled circuit names, maintaining pin order and external wires.
for c in root.findall("circuit"):
    if c.get("name")=="Cotrol_Unit":
        c.set("name","Control_Unit")
        for a in c.findall("a"):
            if a.get("name")=="circuit":a.set("val","Control_Unit")
    if c.get("name")=="mainn":root.remove(c)
    for x in c.findall("comp"):
        if x.get("name")=="regsiter32_file":x.set("name","Register_File")
        if x.get("name")=="Cotrol_Unit":x.set("name","Control_Unit")
main=root.find("circuit[@name='main']")
# New Reset pin is the seventh input (same geometry as previous six).
tun(main,1500,520,"RESET",1,"east",12);wire(main,1500,520,1540,520)
# Gate RAM writes during reset. Replace the input tunnel only.
for t in main.findall("comp[@name='Tunnel']"):
    if t.get("loc")=="(3040,460)":
        for a in t.findall("a"):
            if a.get("name")=="label":a.set("val","MemWriteSafe")
# NOT at (320,930) and AND (450,970) form MemWriteSafe = MemRw & !RESET.
tun(main,220,930,"RESET",1,"east",12);wire(main,220,930,290,930)
comp(main,1,"NOT Gate",320,930)
wire(main,320,930,370,930);wire(main,370,930,370,950);wire(main,370,950,400,950)
tun(main,360,990,"MemRw",1,"east",12);wire(main,360,990,400,990)
comp(main,1,"AND Gate",450,970)
wire(main,450,970,510,970);tun(main,510,970,"MemWriteSafe",1,"west",12)
text(main,210,885,"Disable memory writes during Reset",13,True)
# Label unlabeled half-adder outputs for verification and teaching.
ha=root.find("circuit[@name='Half_Adder']")
for pin in ha.findall("comp[@name='Pin']"):
    if pin.get("loc")=="(620,170)":attr(pin,"label","Sum")
    if pin.get("loc")=="(620,270)":attr(pin,"label","Carry")
# ---------- Shared helpers for the readable top-level and address guards ----------
def inport(c,x,y,label,width=1,travel=60):
    tun(c,x-travel,y,label,width,"east",10); wire(c,x-travel,y,x,y)
def outport(c,x,y,label,width=1,travel=60):
    wire(c,x,y,x+travel,y);tun(c,x+travel,y,label,width,"west",10)
def block(c,name,x,y,inputs,outputs):
    comp(c,None,name,x,y)
    for i,(label,width) in enumerate(inputs):inport(c,x-220,y+20*i,label,width)
    for i,(label,width) in enumerate(outputs):outport(c,x,y+20*i,label,width)
def constant(c,x,y,value,width):
    comp(c,0,"Constant",x,y,width=width,value=hex(value))
def compare_const(c,x,y,net,width,value,out,kind):
    comp(c,3,"Comparator",x,y,width=width,mode="unsigned")
    inport(c,x-40,y-10,net,width)
    constant(c,x-90,y+10,value,width);wire(c,x-90,y+10,x-40,y+10)
    # Comparator outputs >,=,< at y-10,y,y+10
    outport(c,x,y+(10 if kind=="lt" else 0),out)
def two_gate(c,name,x,y,a,b,out,width=1):
    comp(c,1,name,x,y,width=width)
    left=x-(60 if name=="XOR Gate" else 50)
    inport(c,left,y-20,a,width);inport(c,left,y+20,b,width)
    outport(c,x,y,out,width)
def one_not(c,x,y,net,out):
    comp(c,1,"NOT Gate",x,y)
    inport(c,x-30,y,net);outport(c,x,y,out)
def mux2(c,x,y,a,b,sel,out,width=32):
    comp(c,2,"Multiplexer",x,y,width=width,select=1)
    inport(c,x-30,y-10,a,width);inport(c,x-30,y+10,b,width)
    tun(c,x-20,y+50,sel,1,"north",11);wire(c,x-20,y+20,x-20,y+50)
    outport(c,x,y,out,width)
def split_low2(c,x,y,net,out):
    inport(c,x,y,net,32)
    params={"incoming":32,"fanout":2,**{f"bit{i}":("0" if i<2 else "1") for i in range(32)}}
    comp(c,0,"Splitter",x,y,**params)
    outport(c,x+20,y-20,out,2)
def split_bit0(c,x,y,net,out):
    inport(c,x,y,net,2)
    comp(c,0,"Splitter",x,y,incoming=2,fanout=2,bit0=0,bit1=1)
    outport(c,x+20,y-20,out,1)
def rename(c,new):
    c.set("name",new)
    for a in c.findall("a"):
        if a.get("name")=="circuit":a.set("val",new)
# Instruction ROM wrapper: no alias, return NOP for out-of-range/unaligned.
# Keep the actual ROM and bit splitter intact; visible wrapper makes validity explicit.
imcore=root.find("circuit[@name='Instruction_Memory']")
rename(imcore,"Instruction_ROM")
# Mirror the verified 256-word HDL memory image; original first 52 words
# are unchanged, unused valid addresses are NOP rather than zero.
words=(Path(__file__).resolve().parent.parent/"programs/original.hex").read_text().split()
assert len(words)==256
rom_contents=imcore.find("comp[@name='ROM']/a[@name='contents']")
rom_contents.text="addr/data: 10 32\n"+"\n".join(" ".join(words[i:i+8]) for i in range(0,len(words),8))+"\n"
im=circuit("Instruction_Memory")
text(im,60,40,"INSTRUCTION MEMORY  |  byte PC to word ROM",20,True)
input_pin(im,80,100,"Address",32)
block(im,"Instruction_ROM",620,100,[("Address",32)],[("RawInst",32)])
text(im,60,200,"Valid fetch: PC < 1024 and PC[1:0] = 0",14,True)
compare_const(im,360,270,"Address",32,1024,"InRange","lt")
split_low2(im,250,370,"Address","Low2")
compare_const(im,570,370,"Low2",2,0,"Aligned","eq")
two_gate(im,"AND Gate",810,320,"InRange","Aligned","FetchOK")
constant(im,850,120,0x13,32);outport(im,850,120,"NOP",32,40)
mux2(im,1050,200,"NOP","RawInst","FetchOK","Instruction")
output_pin(im,1280,200,"Instruction",32)
text(im,60,445,"Valid addresses index the original word ROM; invalid fetches produce ADDI x0,x0,0 (NOP).",12)
root.insert(list(root).index(imcore),im)

# Data memory wrapper and explicit access check. It is still the student's
# original word RAM with byte/half RMW, but guards prevent aliasing/unaligned stores.
dmcore=root.find("circuit[@name='Data_Memory']");rename(dmcore,"Data_Memory_Core")
check=circuit("Memory_Access_Check")
text(check,60,40,"DATA MEMORY ACCESS CHECK",20,True)
input_pin(check,80,100,"Address",32);input_pin(check,80,150,"Func3",3)
compare_const(check,400,100,"Address",32,4096,"InRange","lt")
split_low2(check,230,245,"Address","Low2")
split_bit0(check,500,245,"Low2","Bit0")
one_not(check,750,225,"Bit0","HalfAligned")
compare_const(check,500,350,"Low2",2,0,"WordAligned","eq")
constant(check,100,420,1,1);outport(check,100,420,"One",1)
constant(check,100,470,0,1);outport(check,100,470,"Zero",1)
text(check,840,85,"Access size / alignment decode",14,True)
mux(check,1120,245,3,"Func3",["One","HalfAligned","WordAligned","Zero","One","HalfAligned","Zero","Zero"],"SizeOK",width=1)
two_gate(check,"AND Gate",1400,245,"InRange","SizeOK","Read_OK")
compare_const(check,400,500,"Func3",3,4,"StoreType","lt")
two_gate(check,"AND Gate",1400,405,"Read_OK","StoreType","Store_OK")
output_pin(check,1660,245,"Read_OK",1);output_pin(check,1660,405,"Store_OK",1)
text(check,60,570,"Byte: any lane. Half-word: even address. Word: multiple of four. Illegal or out-of-range accesses are suppressed.",12)
root.insert(list(root).index(dmcore),check)
dm=circuit("Data_Memory")
text(dm,60,40,"DATA MEMORY  |  4 KiB little-endian",20,True)
for i,(label,width) in enumerate([("Address",32),("Func3",3),("Write_en",1),("Clk",1),("Write_Data",32)]):
    input_pin(dm,80,100+i*40,label,width)
block(dm,"Memory_Access_Check",600,100,[("Address",32),("Func3",3)],[("Read_OK",1),("Store_OK",1)])
two_gate(dm,"AND Gate",600,260,"Write_en","Store_OK","WriteValid")
block(dm,"Data_Memory_Core",1020,100,[("Address",32),("Func3",3),("WriteValid",1),("Clk",1),("Write_Data",32)],[("RawData",32)])
constant(dm,850,340,0,32);outport(dm,850,340,"ZeroWord",32)
mux2(dm,1250,280,"ZeroWord","RawData","Read_OK","Read_Data")
output_pin(dm,1490,280,"Read_Data",32)
text(dm,60,385,"Open Data_Memory_Core to inspect the word RAM, byte selection and sign extension.",12)
root.insert(list(root).index(dmcore),dm)

# Rebuild top level with a compact two-row, labeled-tunnel datapath.
# Top symbols and every wire still point to the actual tested subcircuits.
newmain=circuit("main")
text(newmain,60,35,"RV32I SINGLE-CYCLE PROCESSOR",24,True)
text(newmain,60,75,"FETCH / NEXT PC",15,True)
text(newmain,610,75,"DECODE / REGISTER FILE",15,True)
text(newmain,1180,75,"EXECUTE / MEMORY",15,True)
# clock and reset panel
comp(newmain,0,"Clock",90,115,appearance="classic",label="SystemClk")
outport(newmain,90,115,"CLK",1)
input_pin(newmain,90,165,"Reset",1)
# PC, instruction memory
block(newmain,"Program_Counter",430,230,[("NextPC",32),("Reset",1),("CLK",1)],[("PC_BUS",32),("PC4",32)])
block(newmain,"Instruction_Memory",430,360,[("PC_BUS",32)],[("INST",32)])
text(newmain,60,445,"Next PC mux and JALR alignment",13,True)
mux2(newmain,250,490,"PC4","ALU_BUS","PCSel","RawPC")
# use short direct wire fan for AND mask (32-bit)
comp(newmain,1,"AND Gate",430,600,width=32)
inport(newmain,380,580,"RawPC",32)
constant(newmain,310,620,0xfffffffe,32);wire(newmain,310,620,380,620)
outport(newmain,430,600,"NextPC",32)
# Split fields. All instruction bits not used here route nowhere; the full INST
# bus still goes to decoder and immediate generator.
inport(newmain,720,160,"INST",32)
attrs={"fanout":4,"incoming":32}
for i in range(32):
    attrs[f"bit{i}"]=("0" if 15<=i<=19 else "1" if 20<=i<=24 else "2" if 7<=i<=11 else "3" if 12<=i<=14 else "none")
comp(newmain,0,"Splitter",720,160,**attrs)
# default splitter facing EAST: output ends at x+20, y-40 through y-10.
for i,(name,width) in enumerate([("RS1",5),("RS2",5),("RD",5),("FUNC3",3)]):
    sy=160-40+i*10;ty=100+i*30;bend=760+20*min(i,3-i)
    wire(newmain,740,sy,bend,sy);wire(newmain,bend,sy,bend,ty);wire(newmain,bend,ty,850,ty)
    tun(newmain,850,ty,name,width,"west",11)
block(newmain,"Register_File",970,250,[("RS1",5),("RS2",5),("RD",5),("WB_BUS",32),("RegWEn",1),("CLK",1),("Reset",1)],[("DataA",32),("DataB",32)])
block(newmain,"Immediate_Generator",970,460,[("INST",32),("ImmSel",3)],[("IMM",32)])
# Comparator / mux / ALU
block(newmain,"Branch_Comparator",1550,125,[("DataA",32),("DataB",32),("BrUn",1)],[("BrEq",1),("BrLT",1)])
text(newmain,1180,225,"ALU A = rs1 / PC;  B = rs2 / imm",13,True)
mux2(newmain,1280,275,"DataA","PC_BUS","Asel","ALU_A")
mux2(newmain,1280,415,"DataB","IMM","Bsel","ALU_B")
block(newmain,"ALU_32",1690,335,[("ALU_A",32),("ALU_B",32),("ALUSel",4)],[("ALU_BUS",32)])
block(newmain,"Data_Memory",1690,545,[("ALU_BUS",32),("FUNC3",3),("MemWriteSafe",1),("CLK",1),("DataB",32)],[("MEM",32)])
# WB mux has 4 inputs; unused fourth produces zero so no undefined path.
text(newmain,1180,705,"Write-back mux (MEM / ALU / PC+4)",13,True)
constant(newmain,1170,900,0,32);outport(newmain,1170,900,"ZeroWB",32)
mux(newmain,1570,790,2,"WBSel",["MEM","ALU_BUS","PC4","ZeroWB"],"WB_BUS")
# control and memory reset suppression
text(newmain,60,700,"CONTROL UNIT",15,True)
block(newmain,"Control_Unit",430,745,[("INST",32),("BrEq",1),("BrLT",1)],[("PCSel",1),("ImmSel",3),("RegWEn",1),("BrUn",1),("Asel",1),("Bsel",1),("ALUSel",4),("MemRw",1),("WBSel",2)])
one_not(newmain,710,590,"Reset","Run")
two_gate(newmain,"AND Gate",980,590,"MemRw","Run","MemWriteSafe")
# Plain output pins in a single inspection panel.
text(newmain,620,700,"LIVE PROCESSOR SIGNALS",15,True)
for i,(label,net) in enumerate([("PC","PC_BUS"),("Instruction","INST"),("ALU_Result","ALU_BUS"),("WriteBack","WB_BUS")]):
    y=750+i*55
    tun(newmain,710,y,net,32,"east",12);wire(newmain,710,y,850,y)
    comp(newmain,0,"Pin",850,y,appearance="classic",label=label,width=32,radix="16",type="output",facing="west")
text(newmain,620,980,"Reset clears PC and registers; RAM retains data. Simulate > Reset Simulation clears RAM.",12)
# Preserve main's position in the project and its name.
index=list(root).index(main);root.remove(main);root.insert(index,newmain)

# Rebuild the faulty 32-bit ripple-carry path from the verified one-bit
# full adders. Four eight-bit sections avoid an enormous 10k-pixel circuit.
def grouped_split(c,x,y,whole,group_width,groups,labels):
    n=group_width*groups
    inport(c,x,y,whole,n,70)
    comp(c,0,"Splitter",x,y,fanout=groups,incoming=n,**{f"bit{i}":str(i//group_width) for i in range(n)})
    for j,label in enumerate(labels):
        sy=y-10*groups+j*10;ty=y-10*groups+j*30
        bend=x+30+10*(groups-j)
        wire(c,x+20,sy,bend,sy);wire(c,bend,sy,bend,ty);wire(c,bend,ty,x+150,ty)
        tun(c,x+150,ty,label,group_width,"west",11)
# Verified FULL_Adder subcircuit reused 8 times in the byte adder.
eight=circuit("Adder_8bit")
text(eight,60,35,"8-BIT RIPPLE-CARRY ADDER  |  8 full adders",20,True)
input_pin(eight,80,100,"A",8);input_pin(eight,80,140,"B",8);input_pin(eight,80,180,"Cin",1)
text(eight,60,245,"Split both operands into bits",13,True)
grouped_split(eight,180,360,"A",1,8,[f"A{i}" for i in range(8)])
grouped_split(eight,180,635,"B",1,8,[f"B{i}" for i in range(8)])
text(eight,450,75,"Carry propagates from bit 0 to bit 7",14,True)
for i in range(8):
    x=690+(i//4)*410;y=120+(i%4)*160
    text(eight,x-220,y-22,f"Bit {i}",12,True)
    block(eight,"FULL_Adder",x,y,[(f"A{i}",1),(f"B{i}",1),("Cin" if i==0 else f"C{i}",1)],[(f"S{i}",1),(f"C{i+1}",1)])
text(eight,1170,75,"Combine sum bits",14,True)
grouped_split(eight,1230,230,"Sum",1,8,[f"S{i}" for i in range(8)])
output_pin(eight,1480,500,"Sum",8)
# Carry is output pin at larger y, used by next byte.
comp(eight,0,"Pin",1480,560,appearance="classic",label="Cout",type="output",facing="west")
inport(eight,1480,560,"C8",1,80)
text(eight,450,790,"Cout of each full adder connects to Cin of the following bit.",12)
adder_old=root.find("circuit[@name='Adder_32bit']")
adder=circuit("Adder_32bit")
text(adder,60,35,"32-BIT RIPPLE-CARRY ADDER / SUBTRACTOR",20,True)
text(adder,60,70,"Cin is the SUB control: 0 = A + B; 1 = A + NOT(B) + 1",13)
# Preserve old external pin order: Cin, A, B and Sum, Cout.
input_pin(adder,80,115//10*10,"Cin",1);input_pin(adder,80,150,"A",32);input_pin(adder,80,190,"B",32)
comp(adder,0,"Bit Extender",360,110,in_width=1,out_width=32)
inport(adder,320,110,"Cin",1);outport(adder,360,110,"SubMask",32)
two_gate(adder,"XOR Gate",530,220,"B","SubMask","Bprime",32)
text(adder,60,275,"Split 32-bit operands into four bytes",13,True)
grouped_split(adder,230,360,"A",8,4,[f"ByteA{i}" for i in range(4)])
grouped_split(adder,230,570,"Bprime",8,4,[f"ByteB{i}" for i in range(4)])
text(adder,670,75,"Four 8-bit sections (least significant first)",14,True)
for i in range(4):
    x=970;y=130+i*165
    text(adder,x-220,y-22,f"Bits {i*8+7}:{i*8}",12,True)
    block(adder,"Adder_8bit",x,y,[(f"ByteA{i}",8),(f"ByteB{i}",8),("Cin" if i==0 else f"Carry{i}",1)],[(f"Sum{i}",8),(f"Carry{i+1}",1)])
text(adder,1150,75,"Join four sum bytes",13,True)
grouped_split(adder,1230,230,"Sum",8,4,[f"Sum{i}" for i in range(4)])
output_pin(adder,1520,430,"Sum",32)
comp(adder,0,"Pin",1520,490,appearance="classic",label="Cout",type="output",facing="west")
inport(adder,1520,490,"Carry4",1,80)
text(adder,60,760,"Carry propagates 0 -> 8 -> 16 -> 24 -> 32. Cout=1 on unsigned subtraction means no borrow.",12)
i=list(root).index(adder_old);root.remove(adder_old);root.insert(i,adder);root.insert(i+1,eight)

# Maintain original XML project and ROM, make indentation consistent.
E.indent(tree,space="  ")
tree.write(destination,encoding="UTF-8",xml_declaration=True)
