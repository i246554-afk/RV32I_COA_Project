#!/usr/bin/env python3
"""Replace the main schematic with explicitly routed orthogonal datapath wires.
Usage: python scripts/wire_logisim_main.py source.circ destination.circ
All underlying circuits and the externally visible main interface are retained.
"""
import sys
import xml.etree.ElementTree as E
from collections import defaultdict
from pathlib import Path

tree=E.parse(sys.argv[1]); root=tree.getroot()
old=root.find("circuit[@name='main']")
c=E.Element("circuit", {"name":"main"})
for a in old.findall("a"): c.append(a)
def loc(p): return f"({p[0]},{p[1]})"
def comp(name,p,lib=None,**attrs):
    e=E.SubElement(c,"comp",{"name":name,"loc":loc(p),**({"lib":str(lib)} if lib is not None else {})})
    for k,v in attrs.items(): E.SubElement(e,"a",name=k,val=str(v))
def title(x,y,s,size=15,bold=True):
    comp("Text",(x,y),9,text=s,font=f"SansSerif {'bold' if bold else 'plain'} {size}",halign="left")
def pin(name,p,width=32,output=True):
    comp("Pin",p,0,appearance="classic",label=name,width=width,radix="16" if width==32 else "2",**({"type":"output","facing":"west"} if output else {}))
def mux(p,select=1): comp("Multiplexer",p,2,width=32,select=select)
def constant(p,n): comp("Constant",p,0,width=32,value=hex(n))
# Component positions are chosen to match the native fixed-size symbol ports.
mux((160,360))
comp("AND Gate",(310,360),1,width=32)
constant((230,410),0xfffffffe)
comp("Program_Counter",(600,360))
comp("Instruction_Memory",(950,360))
attrs={"fanout":4,"incoming":32}
for i in range(32):
    attrs[f"bit{i}"]="0" if 15<=i<=19 else "1" if 20<=i<=24 else "2" if 7<=i<=11 else "3" if 12<=i<=14 else "none"
comp("Splitter",(1080,400),0,**attrs)
comp("Register_File",(1550,440))
comp("Immediate_Generator",(1550,740))
comp("Branch_Comparator",(1950,210))
mux((1990,440)); mux((1990,540))
comp("ALU_32",(2340,470))
comp("Data_Memory",(2760,470))
mux((2980,470),2); constant((2860,520),0)
comp("Control_Unit",(1550,1020))
comp("Clock",(150,650),0,appearance="classic",label="SystemClk")
pin("Reset",(150,700),1,False)
comp("NOT Gate",(2370,980),1)
comp("AND Gate",(2540,960),1)
pin("PC",(700,270)); pin("Instruction",(1070,320))
pin("ALU_Result",(2490,370)); pin("WriteBack",(3160,470))

# Nets are defined as branched polylines. Split at each explicit T-junction,
# never at a crossing of independent horizontal and vertical wires.
nets=defaultdict(list)
def route(n,*points):
    for a,b in zip(points,points[1:]):
        assert a!=b and (a[0]==b[0] or a[1]==b[1]), (n,a,b)
        nets[n].append((a,b))
route("RawPC",(160,360),(210,360),(210,340),(260,340))
route("Mask",(230,410),(240,410),(240,380),(260,380))
route("NextPC",(310,360),(380,360))
route("PC",(600,360),(660,360),(730,360))
route("PC",(660,360),(660,300),(660,270),(700,270))
route("PC",(660,300),(1900,300),(1900,450),(1960,450))
route("PC4",(600,380),(630,380),(630,150),(90,150),(90,350),(130,350))
route("PC4",(630,150),(2880,150),(2880,470),(2940,470))
route("WB",(2980,470),(3060,470),(3160,470))
route("WB",(3060,470),(3060,90),(1260,90),(1260,500),(1330,500))
route("ALU",(2340,470),(2410,470),(2440,470),(2540,470))
route("ALU",(2410,470),(2410,370),(2410,120),(60,120),(60,370),(130,370))
route("ALU",(2410,370),(2490,370))
route("ALU",(2440,470),(2440,410),(2920,410),(2920,460),(2940,460))
route("INST",(950,360),(1010,360),(1040,360),(1040,400),(1080,400))
route("INST",(1010,360),(1010,320),(1070,320))
route("INST",(1040,400),(1040,740),(1040,1020),(1330,1020))
route("INST",(1040,740),(1330,740))
route("RS1",(1100,360),(1140,360),(1140,440),(1330,440))
route("RS2",(1100,370),(1160,370),(1160,460),(1330,460))
route("RD",(1100,380),(1180,380),(1180,480),(1330,480))
route("FUNC3",(1100,390),(1200,390),(1200,840),(2500,840),(2500,490),(2540,490))
route("DataA",(1550,440),(1630,440),(1660,440),(1660,430),(1960,430))
route("DataA",(1630,440),(1630,210),(1730,210))
route("DataB",(1550,460),(1640,460),(1700,460),(1700,530),(1960,530))
route("DataB",(1640,460),(1640,230),(1730,230))
route("DataB",(1700,530),(1700,810),(2480,810),(2480,550),(2540,550))
route("IMM",(1550,740),(1900,740),(1900,550),(1960,550))
route("A",(1990,440),(2040,440),(2040,470),(2120,470))
route("B",(1990,540),(2060,540),(2060,490),(2120,490))
route("MEM",(2760,470),(2820,470),(2820,450),(2940,450))
route("ZeroWB",(2860,520),(2900,520),(2900,480),(2940,480))
# Control and clock/reset signals are also physical wires.
route("PCSel",(1550,1020),(1580,1020),(1580,1270),(20,1270),(20,430),(140,430),(140,380))
route("ImmSel",(1550,1040),(1600,1040),(1600,870),(1280,870),(1280,760),(1330,760))
route("RegWEn",(1550,1060),(1610,1060),(1610,900),(1250,900),(1250,520),(1330,520))
route("BrUn",(1550,1080),(1620,1080),(1620,250),(1730,250))
route("Asel",(1550,1100),(1650,1100),(1650,480),(1970,480),(1970,460))
route("Bsel",(1550,1120),(1670,1120),(1670,590),(1970,590),(1970,560))
route("ALUSel",(1550,1140),(2080,1140),(2080,510),(2120,510))
route("MemRw",(1550,1160),(2440,1160),(2440,940),(2490,940))
route("WBSel",(1550,1180),(2960,1180),(2960,490))
route("BrEq",(1950,210),(2000,210),(2000,990),(1300,990),(1300,1040),(1330,1040))
route("BrLT",(1950,230),(2020,230),(2020,970),(1290,970),(1290,1060),(1330,1060))
route("CLK",(150,650),(330,650),(330,400),(380,400))
route("CLK",(330,650),(330,880),(1220,880),(2520,880),(2520,530),(2540,530))
route("CLK",(1220,880),(1220,540),(1330,540))
route("Reset",(150,700),(350,700),(350,380),(380,380))
route("Reset",(350,700),(350,910),(1240,910),(2320,910),(2320,980),(2340,980))
route("Reset",(1240,910),(1240,560),(1330,560))
route("Run",(2370,980),(2490,980))
route("MemWriteSafe",(2540,960),(2580,960),(2580,650),(2460,650),(2460,510),(2540,510))

# Emit explicit segments. Validate no two different nets overlap or meet end-to-end.
def horizontal(s): return s[0][1]==s[1][1]
def normalize(s): return tuple(sorted(s))
def intersects(a,b):
    a=normalize(a); b=normalize(b)
    if horizontal(a)==horizontal(b):
        if horizontal(a):
            return a[0][1]==b[0][1] and max(a[0][0],b[0][0])<=min(a[1][0],b[1][0])
        return a[0][0]==b[0][0] and max(a[0][1],b[0][1])<=min(a[1][1],b[1][1])
    h,v=(a,b) if horizontal(a) else (b,a)
    p=(v[0][0],h[0][1])
    # Crossing interior-to-interior is safe; endpoint touching is not.
    return h[0][0]<=p[0]<=h[1][0] and v[0][1]<=p[1]<=v[1][1] and (p in h or p in v)
errors=[]
for i,(n,segs) in enumerate(nets.items()):
    for m,other in list(nets.items())[:i]:
        for a in segs:
            for b in other:
                if intersects(a,b):errors.append(f"{n} {a} touches {m} {b}")
if errors:
    print("\n".join(errors),file=sys.stderr)
    raise SystemExit("Unsafe contact between independent electrical nets")
for segs in nets.values():
    for a,b in segs: E.SubElement(c,"wire",{"from":loc(a),"to":loc(b)})
# Stage headings and a few essential bus labels, away from routing tracks.
title(60,35,"RV32I SINGLE-CYCLE PROCESSOR | WIRED DATAPATH",24)
title(375,310,"INSTRUCTION FETCH")
title(1320,390,"DECODE / REGISTER FILE")
title(1720,180,"BRANCH COMPARISON")
title(2110,435,"EXECUTE")
title(2530,435,"DATA MEMORY")
title(2890,395,"WRITE-BACK")
title(1320,710,"IMMEDIATE GENERATOR")
title(1320,950,"CONTROL UNIT")
title(60,595,"CLOCK / RESET")
title(2480,1030,"Memory write = MemRw AND NOT Reset",12,False)
title(2230,1340,"Reset clears PC and registers; RAM writes are disabled during reset.",13,False)
title(1340,78,"Write-back bus",12,False)
title(700,113,"ALU branch/jump target",12,False)
title(700,143,"PC + 4",12,False)
title(215,310,"Next PC (bit 0 cleared)",12,False)
title(1750,410,"A select",12,False)
title(1760,515,"B select",12,False)
title(2100,800,"Store data (rs2)",12,False)
title(2100,830,"funct3",12,False)
idx=list(root).index(old); root.remove(old); root.insert(idx,c)
E.indent(tree,space="  ")
tree.write(sys.argv[2],encoding="UTF-8",xml_declaration=True)
print(f"Main: {len(nets)} routed nets, {len(c.findall('wire'))} wire segments, no tunnels")
