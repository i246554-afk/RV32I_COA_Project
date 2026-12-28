#!/usr/bin/env python3
"""Render actual VCD values, including invalid/bubble stages. Requires matplotlib.
Values sampled 1 ns after rising edges (all delta cycles settled).
"""
from pathlib import Path
from bisect import bisect_right
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

def read_vcd(path):
    scopes=[]; ids={}; changes={}; t=0
    with open(path) as f:
        for line in f:
            tokens=line.split()
            if not tokens: continue
            a=tokens[0]
            if a=="$scope": scopes.append(tokens[2])
            elif a=="$upscope": scopes.pop()
            elif a=="$var":
                code=tokens[3]
                ids[".".join(scopes+[tokens[4]])]=code
                changes.setdefault(code,[])
            elif a=="$enddefinitions": break
        for line in f:
            line=line.strip()
            if not line: continue
            if line[0]=="#": t=int(line[1:])
            elif line[0] in "01xz":
                if line[1:] in changes: changes[line[1:]].append((t,line[0]))
            elif line[0]=="b":
                bits,code=line[1:].split()
                if code in changes: changes[code].append((t,bits))
    return ids,changes

ids,changes=read_vcd("results/hazards.vcd")
prefix="hazard_testbench.test."
def at(name,t):
    arr=changes[ids[prefix+name]]
    idx=bisect_right(arr,(t,"z"*128))-1
    if idx<0 or any(x in arr[idx][1] for x in "xz"): return None
    return int(arr[idx][1],2)

cycles=list(range(1,68))
# Cycle 1 posedge t=15 ns; sample t=16 ns.
def sample(name,c): return at(name,(16+10*(c-1))*1000)
def p(c): return sample("dy.pc",c)
def stage(c,name):
    if name=="IF": return p(c)
    node={"ID":"if_id","EX":"id_ex","MEM":"ex_mem","WB":"mem_wb"}[name]
    return sample("dy."+node+"_pc",c) if sample("dy."+node+"_valid",c)==1 else None
stall=[c for c in cycles if sample("dy.stall",c)==1]
flush=[c for c in cycles if sample("dy.flush",c)==1]
print("Stalls asserted after cycles",stall,"Redirects asserted after cycles",flush)

def render(start,end,filename,title,subtitle):
    cs=list(range(start,end+1)); n=len(cs)
    rows=["IF PC","ID PC","EX PC","MEM PC","WB PC","Forward A","Forward B","Stall","Flush","EX taken","Predicted next PC","Actual next PC"]
    fig,ax=plt.subplots(figsize=(max(10.5,n*0.87+2.6),6.1),dpi=150)
    fig.patch.set_facecolor("white"); ax.set_xlim(-2.4,n); ax.set_ylim(-.8,len(rows)+1.2); ax.axis("off")
    colors={"IF":"#e2e8f0","ID":"#dbeafe","EX":"#ede9fe","MEM":"#dcfce7","WB":"#fef3c7"}
    for j,c in enumerate(cs):
        ax.text(j+.5,len(rows)+.35,f"C{c}\n{16+10*(c-1)} ns",ha="center",va="center",fontsize=9,color="#334155")
    for i,row in enumerate(rows):
        y=len(rows)-1-i
        ax.text(-.1,y+.5,row,ha="right",va="center",fontsize=10,fontweight="bold",color="#26354a")
        for j,c in enumerate(cs):
            face="#f8fafc"; label="–"; txt="#24364a"
            if i<5:
                stage_name=row.split()[0]; v=stage(c,stage_name)
                if v is not None: label=f"{v:03X}"; face=colors[stage_name]
                else: face="#f1f5f9"; txt="#94a3b8"; label="bubble"
            elif row.startswith("Forward"):
                v=sample("dy.forward_"+row[-1].lower(),c)
                valid=sample("dy.id_ex_valid",c)
                if valid and v is not None:
                    label=f"{v:02b}"; face="#ddd6fe" if v else "#f8fafc"
            elif row in ("Stall","Flush","EX taken"):
                name={"Stall":"stall","Flush":"flush","EX taken":"ex_taken"}[row]
                v=sample("dy."+name,c)
                if row=="EX taken" and not sample("dy.id_ex_valid",c): v=None
                label=str(v) if v is not None else "–"
                if v==1: face="#fed7aa" if row=="Stall" else "#fecaca" if row=="Flush" else "#bfdbfe"
            else:
                name="id_ex_pred" if row=="Predicted next PC" else "actual_next_pc"
                v=sample("dy."+name,c) if sample("dy.id_ex_valid",c) else None
                if v is not None: label=f"{v:03X}"
            ax.add_patch(Rectangle((j+.025,y+.05),.95,.90,facecolor=face,edgecolor="white",lw=.5))
            ax.text(j+.5,y+.5,label,ha="center",va="center",fontsize=9,color=txt,family="monospace" if label!="bubble" else "sans-serif")
    fig.suptitle(title,fontsize=18,fontweight="bold",x=.06,ha="left",y=.98,color="#15253c")
    fig.text(.06,.925,subtitle,fontsize=10,color="#52647a",ha="left")
    fig.text(.06,.03,"Source: results/hazards.vcd • Icarus Verilog • stage PCs hex • sample 1 ns after rising edge • controls apply to next edge",fontsize=9,color="#52647a")
    fig.subplots_adjust(left=.03,right=.985,top=.865,bottom=.075)
    fig.savefig(filename,bbox_inches="tight",pad_inches=.18); plt.close(fig)
render(stall[0]-2,stall[1]+3,"results/load_use_waveform.png",
       "Load-use interlock and register forwarding",
       "Orange stall holds IF / ID for one edge; the following EX cell is a bubble. Forwarding 10 = EX/MEM, 01 = MEM/WB.")
render(flush[1]-2,flush[1]+10,"results/branch_waveform.png",
       "Dynamic branch prediction and misprediction recovery",
       "Red flush redirects the PC to the actual next address and invalidates the two younger stages.")
