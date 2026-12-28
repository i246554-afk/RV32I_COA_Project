#!/usr/bin/env python3
"""Restore one flat register-file circuit using the original comparator/AND
write selection and two levels of read multiplexers, without bank subcircuits.
Usage: python scripts/restore_flat_register_file.py input.circ output.circ
The original main circuit's external register-file ports are unchanged.
"""
import sys
import xml.etree.ElementTree as E

tree=E.parse(sys.argv[1]); root=tree.getroot()
old=root.find("circuit[@name='Register_File']")
assert old is not None
c=E.Element("circuit",{"name":"Register_File"})
for a in old.findall("a"): c.append(a)
def loc(x,y):return f"({x},{y})"
def comp(name,x,y,lib,**attrs):
    p=E.SubElement(c,"comp",{"lib":str(lib),"loc":loc(x,y),"name":name})
    for k,v in attrs.items(): E.SubElement(p,"a",name=k,val=str(v))
    return p
def wire(x,y,a,b):
    if (x,y)!=(a,b):
        assert x==a or y==b
        E.SubElement(c,"wire",{"from":loc(x,y),"to":loc(a,b)})
def label(x,y,s,size=13,bold=False):
    comp("Text",x,y,9,text=s,font=f"SansSerif {'bold' if bold else 'plain'} {size}",halign="left")
def tun(x,y,name,width=1,facing="east",font=11):
    comp("Tunnel",x,y,0,label=name,width=width,facing=facing,labelfont=f"SansSerif plain {font}")
def input_pin(x,y,name,width):
    comp("Pin",x,y,0,label=name,width=width,appearance="classic",radix="16" if width==32 else "2")
    wire(x,y,x+40,y);tun(x+40,y,name,width,"west")
def output_pin(x,y,name,width=32):
    comp("Pin",x,y,0,label=name,width=width,appearance="classic",radix="16",type="output",facing="west")
    tun(x-50,y,name,width,"east");wire(x-50,y,x,y)
def constant(x,y,width,value):
    comp("Constant",x,y,0,width=width,value=hex(value))
label(60,30,"REGISTER FILE | 32 REGISTER ADDRESSES, ONE CIRCUIT",23,True)
label(60,70,"Write: AddrD comparator + RegWEn.  Read: two independent multiplexer paths.",14)
label(60,110,"Shared inputs",15,True)
for i,(name,width) in enumerate([("AddrA",5),("AddrB",5),("AddrD",5),("DataD",32),("RegWEn",1),("CLK",1),("Reset",1)]):
    input_pin(80,140+i*50,name,width)
# All architectural registers are actual components in this one circuit.
# The columns are only physical placement; there is no bank select or bank module.
for n in range(32):
    col,row=divmod(n,11)
    x=340+col*700; y=160+row*180
    label(x,y-20,f"x{n}" if n else "x0 — hardwired zero",15,True)
    if n==0:
        constant(x+260,y+20,32,0)
        wire(x+260,y+20,x+340,y+20);tun(x+340,y+20,"R_0",32,"west")
        label(x,y+80,"Writes to x0 are ignored.",12)
        continue
    # Original student's one equality comparator and one write-enable AND for each rd.
    comp("Comparator",x+160,y+20,3,width=5)
    tun(x+70,y+10,"AddrD",5);wire(x+70,y+10,x+120,y+10)
    constant(x+70,y+30,5,n);wire(x+70,y+30,x+120,y+30)
    comp("AND Gate",x+290,y+40,1)
    wire(x+160,y+20,x+240,y+20)
    tun(x+190,y+60,"RegWEn");wire(x+190,y+60,x+240,y+60)
    comp("Register",x+450,y-10,5,appearance="logisim_evolution",width=32,label=f"x{n}",labelfont="SansSerif bold 12")
    tun(x+390,y+20,"DataD",32);wire(x+390,y+20,x+450,y+20)
    wire(x+290,y+40,x+450,y+40)
    tun(x+390,y+60,"CLK");wire(x+390,y+60,x+450,y+60)
    wire(x+480,y+80,x+480,y+110);tun(x+480,y+110,"Reset",1,"north")
    wire(x+510,y+20,x+560,y+20);tun(x+560,y+20,f"R_{n}",32,"west")
# Read mux tree retains the original student's low 3/high 2 bit split and
# four 8-to-1 muxes per port. A 4-to-1 final mux eliminates the original
# unnecessary high-bit extender/unselected inputs; all 32 addresses still map.
def split(x,y,port):
    tun(x-70,y,"Addr"+port,5);wire(x-70,y,x,y)
    comp("Splitter",x,y,0,incoming=5,fanout=2,bit0=0,bit1=0,bit2=0,bit3=1,bit4=1)
    for j,(name,bitwidth) in enumerate([("Lo"+port,3),("Hi"+port,2)]):
        oy=y-20+j*10; ex=x+120; ey=y-40+j*60; bx=x+40+20*j
        wire(x+20,oy,bx,oy);wire(bx,oy,bx,ey);wire(bx,ey,ex,ey)
        tun(ex,ey,name,bitwidth,"west")
def mux(x,y,select,name,inputs,out):
    comp("Multiplexer",x,y,2,width=32,select=select)
    count=2**select
    for i,net in enumerate(inputs):
        yy=y-count//2*10+i*10
        ty=y-count//2*30+i*30
        bend=x-60-20*min(i,count-i-1)
        tun(x-210,ty,net,32)
        wire(x-210,ty,bend,ty);wire(bend,ty,bend,yy);wire(bend,yy,x-40,yy)
    yy=y+count//2*10
    wire(x-20,yy,x-20,yy+50);tun(x-20,yy+50,name,select,"north")
    wire(x,y,x+50,y);tun(x+50,y,out,32,"west")
for i,port in enumerate(("A","B")):
    y=2410+i*425
    label(60,y-230,f"READ PORT {port} — select any x0 through x31",17,True)
    split(150,y,port)
    for k in range(4):
        x=660+435*k
        label(x-230,y-165,f"x{k*8}–x{k*8+7}",13,True)
        mux(x,y,3,"Lo"+port,[f"R_{n}" for n in range(8*k,8*k+8)],f"Read{port}{k}")
    label(2170,y-165,"Final read selection",13,True)
    mux(2440,y,2,"Hi"+port,[f"Read{port}{k}" for k in range(4)],"Data"+port)
    output_pin(2670,y,"Data"+port)
label(60,3130,"All 31 stored registers and the x0 constant are in this single circuit. Rising-edge writes; asynchronous independent reads; reset clears x1–x31.",14)
idx=list(root).index(old);root.remove(old);root.insert(idx,c)
for bank in list(root.findall("circuit")):
    if bank.get("name","").startswith("Register_Bank_"):root.remove(bank)
E.indent(tree,space="  ");tree.write(sys.argv[2],encoding="UTF-8",xml_declaration=True)
assert len(c.findall("comp[@name='Register']"))==31
print("Register_File: 31 registers + constant x0, 31 comparators, 31 write gates, two read paths; no bank circuits")
