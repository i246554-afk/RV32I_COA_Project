// Headless verification using Logisim-evolution 5.0.0's circuit engine.
// Compile against its all.jar; see README. Does not use an HDL substitute.
import java.io.File;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import com.cburch.logisim.circuit.CircuitState;
import com.cburch.logisim.data.Value;
import com.cburch.logisim.file.Loader;
import com.cburch.logisim.file.LogisimFile;
import com.cburch.logisim.instance.Instance;
import com.cburch.logisim.instance.StdAttr;
import com.cburch.logisim.proj.Project;
import com.cburch.logisim.std.wiring.Pin;

public class LogisimCheck {
    static CircuitState state;
    static Map<String,Instance> pins;
    static void open(Project project, LogisimFile file, String name) {
        state=CircuitState.createRootState(project,file.getCircuit(name),Thread.currentThread());
        pins=new HashMap<>();
        for(var comp:state.getCircuit().getNonWires()) {
            if(comp.getFactory() instanceof Pin) {
                var inst=Instance.getInstanceFor(comp);
                pins.put(inst.getAttributeValue(StdAttr.LABEL),inst);
            }
        }
        state.getPropagator().propagate();
    }
    static void drive(String label,long value) {
        var pin=pins.get(label);
        var pstate=state.getInstanceState(pin);
        Pin.FACTORY.driveInputPin(pstate,Value.createKnown(Pin.FACTORY.getWidth(pin),value));
        state.markComponentAsDirty(pin.getComponent());
    }
    static long read(String label) {
        var value=Pin.FACTORY.getValue(state.getInstanceState(pins.get(label)));
        if(!value.isFullyDefined()) throw new AssertionError(label+" undefined: "+value);
        return value.toLongValue() & 0xffffffffL;
    }
    static void expect(String label,long expected) {
        long got=read(label);
        if(got!=expected) throw new AssertionError(String.format("%s expected %08x got %08x",label,expected,got));
    }
    static void settle() {
        state.getPropagator().propagate();
        if(state.getPropagator().isOscillating()) throw new AssertionError("oscillating circuit");
    }
    static void tick() {
        state.getPropagator().toggleClocks();
        settle();
    }
    static int vectors(Project proj, LogisimFile f,String circuit,String path) throws Exception {
        var lines=Files.readAllLines(Path.of(path));
        String[] labels=lines.get(0).trim().split("\\s+");
        int passed=0;
        for(String row:lines.subList(1,lines.size())) {
            if(row.isBlank() || row.startsWith("#")) continue;
            open(proj,f,circuit);
            String[] vals=row.trim().split("\\s+");
            for(int j=0;j<labels.length;j++) {
                String key=labels[j].replaceAll("\\[.*\\]","");
                if(Pin.FACTORY.isInputPin(pins.get(key))) drive(key,Long.decode(vals[j]));
            }
            settle();
            for(int j=0;j<labels.length;j++) {
                String key=labels[j].replaceAll("\\[.*\\]","");
                if(!Pin.FACTORY.isInputPin(pins.get(key))) expect(key,Long.decode(vals[j]));
            }
            passed++;
        }
        System.out.println("PASS "+circuit+": "+passed+" vectors");
        return passed;
    }
    static void pulse(String clock) {
        drive(clock,0); settle(); drive(clock,1); settle(); drive(clock,0); settle();
    }
    static void sequentialBlocks(Project project,LogisimFile file) {
        open(project,file,"Register_File");
        drive("Reset",1); settle(); drive("Reset",0); settle();
        drive("CLK",0); drive("RegWEn",1); drive("AddrD",1); drive("DataD",10); pulse("CLK");
        drive("AddrD",31); drive("DataD",0xffffffffL); pulse("CLK");
        drive("AddrD",0); drive("DataD",0x12345678); pulse("CLK");
        drive("RegWEn",0); drive("AddrD",2); drive("DataD",11); pulse("CLK");
        drive("AddrA",1); drive("AddrB",31); settle(); expect("DataA",10); expect("DataB",0xffffffffL);
        drive("AddrA",0); drive("AddrB",2); settle(); expect("DataA",0); expect("DataB",0);
        // Unique data per address, both read ports across all 4 banks.
        drive("RegWEn",1);
        for(int r=0;r<32;r++) {
            drive("AddrD",r); drive("DataD",0xabc00000L+r); pulse("CLK");
        }
        drive("RegWEn",0); drive("AddrD",15); drive("DataD",0x1234); pulse("CLK");
        for(int a=0;a<32;a++) for(int b=0;b<32;b++) {
            drive("AddrA",a); drive("AddrB",b); settle();
            expect("DataA",a==0?0:0xabc00000L+a); expect("DataB",b==0?0:0xabc00000L+b);
        }
        drive("Reset",1); drive("RegWEn",1); drive("AddrD",31); drive("DataD",1234);
        pulse("CLK"); drive("Reset",0); drive("RegWEn",0);
        for(int r=0;r<32;r++) {
            drive("AddrA",r); drive("AddrB",31-r); settle();
            expect("DataA",0); expect("DataB",0);
        }
        System.out.println("PASS Register file: all 31 writable registers, x0, 1024 independent read-port pairs, disabled write and reset while write enabled");

        open(project,file,"Data_Memory");
        drive("Clk",0); drive("Address",20); drive("Write_Data",0xdeadbeefL); drive("Func3",2); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); settle(); expect("Read_Data",0xdeadbeefL);
        drive("Func3",0); settle(); expect("Read_Data",0xffffffefL);
        drive("Func3",4); settle(); expect("Read_Data",0xef);
        drive("Func3",1); settle(); expect("Read_Data",0xffffbeefL);
        drive("Address",21); drive("Write_Data",0xaa); drive("Func3",0); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); drive("Address",20); drive("Func3",2); settle(); expect("Read_Data",0xdeadaaefL);
        // All byte lanes and both aligned half-word lanes.
        drive("Address",20); drive("Func3",2); drive("Write_Data",0x807fff01L); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0);
        int[] bytes={1,255,127,128};
        for(int j=0;j<4;j++) {
            drive("Address",20+j); drive("Func3",4); settle(); expect("Read_Data",bytes[j]);
            drive("Func3",0); settle(); expect("Read_Data",((long)(byte)bytes[j])&0xffffffffL);
        }
        drive("Address",20); drive("Func3",5); settle(); expect("Read_Data",0xff01);
        drive("Address",22); drive("Func3",5); settle(); expect("Read_Data",0x807f);
        drive("Func3",1); settle(); expect("Read_Data",0xffff807fL);
        drive("Address",22); drive("Write_Data",0x1234); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); drive("Address",20); drive("Func3",2); settle(); expect("Read_Data",0x1234ff01);
        // Invalid stores cannot alter the original word. Invalid reads yield zero.
        for(long bad:new long[]{21,22,23,4116,0x80000014L}) {
            drive("Address",bad); drive("Func3",2); drive("Write_Data",0xffffffffL); drive("Write_en",1); pulse("Clk");
            drive("Write_en",0); settle(); expect("Read_Data",0);
        }
        drive("Address",21); drive("Func3",1); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); settle(); expect("Read_Data",0);
        drive("Address",20); drive("Func3",2); settle(); expect("Read_Data",0x1234ff01);
        drive("Address",4092); drive("Write_Data",0x87654321L); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); settle(); expect("Read_Data",0x87654321L);
        drive("Address",4095); drive("Func3",4); settle(); expect("Read_Data",0x87);
        drive("Address",4096); settle(); expect("Read_Data",0);
        System.out.println("PASS Data memory: all byte/half lanes, sign and zero extension, partial writes, boundary word, invalid read/store guard");

        open(project,file,"Program_Counter");
        drive("Clock",0); drive("Reset",1); settle(); expect("PC",0);
        drive("Reset",0); drive("NextPC",4); pulse("Clock"); expect("PC",4); expect("PC_Plus4",8);
        drive("NextPC",8); pulse("Clock"); expect("PC",8);
        drive("NextPC",0x40); pulse("Clock"); expect("PC",0x40); expect("PC_Plus4",0x44);
        System.out.println("PASS PC: reset, +4 stepping, redirected target");
    }
    static void gateAndControlBlocks(Project project,LogisimFile file) {
        open(project,file,"Half_Adder");
        for(int a=0;a<2;a++) for(int b=0;b<2;b++) {
            drive("A",a); drive("B",b); settle(); expect("Sum",a^b); expect("Carry",a&b);
        }
        System.out.println("PASS Half_Adder: all 4 combinations");
        open(project,file,"FULL_Adder");
        for(int a=0;a<2;a++) for(int b=0;b<2;b++) for(int cin=0;cin<2;cin++) {
            drive("A",a); drive("B",b); drive("Cin",cin); settle();
            expect("S",(a+b+cin)&1); expect("Cout",(a+b+cin)>>1);
        }
        System.out.println("PASS FULL_Adder: all 8 combinations");
        open(project,file,"Adder_32bit");
        var rng=new java.util.Random(6554);
        long[] edges={0,1,0xffffffffL,0x80000000L,0x7fffffffL,0xaaaaaaaaL,0x55555555L};
        for(long a:edges) for(long b:edges) for(int cin=0;cin<2;cin++) {
            drive("A",a);drive("B",b);drive("Cin",cin);settle();
            long result=a+(cin==1?(b^0xffffffffL):b)+cin;expect("Sum",result&0xffffffffL);expect("Cout",result>>>32);
        }
        for(int i=0;i<32;i++) {
            long a=Integer.toUnsignedLong(rng.nextInt()),b=Integer.toUnsignedLong(rng.nextInt());
            int cin=i&1;drive("A",a);drive("B",b);drive("Cin",cin);settle();
            long result=a+(cin==1?(b^0xffffffffL):b)+cin;expect("Sum",result&0xffffffffL);expect("Cout",result>>>32);
        }
        System.out.println("PASS Adder_32bit: 130 add/subtract edge/random cases including carry/no-borrow");
        open(project,file,"ALU_32");
        for(int op=0;op<=10;op++) for(int i=0;i<16;i++) {
            int a=rng.nextInt(),b=rng.nextInt(),sh=b&31;
            int value=switch(op) {
                case 0 -> a+b; case 1 -> a-b; case 2 -> a<<sh;
                case 3 -> a<b?1:0; case 4 -> Integer.compareUnsigned(a,b)<0?1:0;
                case 5 -> a^b; case 6 -> a>>>sh; case 7 -> a>>sh;
                case 8 -> a|b; case 9 -> a&b; default -> b;
            };
            drive("A",Integer.toUnsignedLong(a));drive("B",Integer.toUnsignedLong(b));drive("ALU_Sel",op);settle();expect("Result",Integer.toUnsignedLong(value));
        }
        System.out.println("PASS ALU_32: 176 deterministic random cases across all 11 operation codes");
        open(project,file,"Memory_Access_Check");
        for(long base:new long[]{0,4092,4096,0x80000000L}) for(int off=0;off<4;off++) for(int fun=0;fun<8;fun++) {
            long addr=base+off;
            boolean valid=addr<4096 && (fun==0||fun==4||((fun==1||fun==5)&&(off%2==0))||fun==2&&off==0);
            drive("Address",addr);drive("Func3",fun);settle();
            expect("Read_OK",valid?1:0);expect("Store_OK",valid&&fun<=2?1:0);
        }
        System.out.println("PASS Memory_Access_Check: 128 range, size, alignment and direction cases");
        open(project,file,"Instruction_Memory");
        for(long bad:new long[]{1,2,3,1024,4096,0x80000000L}) {
            drive("Address",bad);settle();expect("Instruction",0x13);
        }
        System.out.println("PASS Instruction_Memory: six invalid/misaligned fetches return NOP");
    }
    static void checkControl(Project project,LogisimFile file) throws Exception {
        open(project,file,"Control_Unit");
        var seen=new java.util.HashSet<String>(); int checked=0;
        for(String row:Files.readAllLines(Path.of("programs/isa.hex"))) {
            long inst=Long.parseUnsignedLong(row.trim(),16);
            int opcode=(int)(inst&127),fun=(int)((inst>>12)&7),bit30=(int)((inst>>30)&1);
            String key=opcode+":"+fun+":"+(opcode==0x33||opcode==0x13&&fun==5?bit30:0);
            if(!seen.add(key))continue;
            for(int eq=0;eq<2;eq++) for(int lt=0;lt<2;lt++) {
                int pcSel=0,reg=0,mem=0,imm=-1,asel=-1,bsel=-1,alu=-1,wb=-1,brun=-1;
                if(opcode==0x33||opcode==0x13) {
                    reg=1;wb=1;asel=0;bsel=opcode==0x13?1:0;
                    if(opcode==0x13)imm=0;
                    alu=switch(fun){case 0 -> opcode==0x33&&bit30==1?1:0;case 1->2;case 2->3;case 3->4;case 4->5;case 5->bit30==1?7:6;case 6->8;default->9;};
                } else if(opcode==3||opcode==0x23) {
                    reg=opcode==3?1:0;mem=opcode==0x23?1:0;imm=opcode==3?0:1;asel=0;bsel=1;alu=0;
                    if(reg==1)wb=0;
                } else if(opcode==0x63) {
                    imm=2;asel=1;bsel=1;alu=0;brun=fun>=6?1:0;
                    pcSel=switch(fun){case 0->eq;case 1->1-eq;case 4,6->lt;case 5,7->1-lt;default->0;};
                } else if(opcode==0x6f||opcode==0x67) {
                    reg=1;wb=2;pcSel=1;imm=opcode==0x6f?4:0;asel=opcode==0x6f?1:0;bsel=1;alu=0;
                } else if(opcode==0x37||opcode==0x17) {
                    reg=1;wb=1;imm=3;bsel=1;asel=opcode==0x17?1:-1;alu=opcode==0x17?0:10;
                } else continue;
                drive("Instructions",inst);drive("BrEq",eq);drive("BrLT",lt);settle();
                try {
                    expect("PCSel",pcSel);expect("RegWEn",reg);expect("MemRw",mem);
                    if(imm>=0) expect("ImmSel",imm);
                    if(asel>=0) expect("Asel",asel);
                    if(bsel>=0) expect("Bsel",bsel);
                    if(alu>=0) expect("ALUSel",alu);
                    if(wb>=0) expect("WBSel",wb);
                    if(brun>=0 && fun>=4) expect("BrUn",brun);
                } catch(AssertionError ex) {throw new AssertionError(String.format("Control instruction %08x eq=%d lt=%d: %s",inst,eq,lt,ex.getMessage()));}
                checked++;
            }
        }
        System.out.println("PASS Control_Unit: "+checked+" direct legal-decode/branch-flag combinations");
    }
    static void romContents(Project project,LogisimFile file,String program) throws Exception {
        open(project,file,"Instruction_Memory");
        var rows=Files.readAllLines(Path.of(program));
        for(int i=0;i<rows.size();i++) {
            drive("Address",4*i);settle();expect("Instruction",Long.parseUnsignedLong(rows.get(i).trim(),16));
        }
        System.out.println("PASS Instruction_ROM: "+rows.size()+" words match "+program);
    }
    public static void main(String[] args) {
        try { run(args); System.exit(0); }
        catch (Throwable failure) { failure.printStackTrace(); System.exit(1); }
    }
    static void run(String[] args) throws Exception {
        var loader=new Loader(null);
        var file=loader.openLogisimFile(new File(args[0]),new HashMap<>());
        var project=new Project(file);
        try {
            vectors(project,file,"ALU_32","logisim/vectors/alu.txt");
            vectors(project,file,"Branch_Comparator","logisim/vectors/branch.txt");
            vectors(project,file,"Immediate_Generator","logisim/vectors/immediate.txt");
            gateAndControlBlocks(project,file);
            checkControl(project,file);
            romContents(project,file,args.length>1?(args[1].contains("hazards")?"programs/hazards.hex":"programs/isa.hex"):"programs/original.hex");
            sequentialBlocks(project,file);
            open(project,file,"main");
            drive("Reset",1); settle(); tick(); tick();
            drive("Reset",0); settle();
            System.out.println("Cycle PC       Instruction ALU      WB");
            if(args.length>1) {
                int index=0;
                for (String row:Files.readAllLines(Path.of(args[1]))) {
                    String[] fields=row.split("\\s+");
                    long pc=Long.parseUnsignedLong(fields[0],16);
                    try {
                        expect("PC",pc);
                        expect("Instruction",Long.parseUnsignedLong(fields[1],16));
                        expect("ALU_Result",Long.parseUnsignedLong(fields[2],16));
                        if(fields[4].equals("1")) expect("WriteBack",Long.parseUnsignedLong(fields[3],16));
                    } catch(AssertionError failure) {
                        throw new AssertionError(String.format("Instruction %d PC %08x: %s",index,pc,failure.getMessage()));
                    }
                    System.out.printf("%3d %08x %08x %08x %08x%n",index++,pc,read("Instruction"),read("ALU_Result"),read("WriteBack"));
                    tick(); tick();
                }
                System.out.println("PASS "+index+" executed instructions match the HDL PC/instruction/ALU and active WB trace");
                return;
            }
            int cycles=0;
            for(;cycles<100;cycles++) {
                long pc=read("PC"), inst=read("Instruction");
                long alu=read("ALU_Result"), wb=read("WriteBack");
                System.out.printf("%3d %08x %08x %08x %08x%n",cycles,pc,inst,alu,wb);
                if(pc==0xcc) break;
                tick(); tick();
            }
            if(cycles==100) throw new AssertionError("original program did not reach terminal PC");
            System.out.println("PASS main reached original terminal PC");
        } finally {
            project.getSimulator().shutDown();
        }
    }
}
