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
        open(project,file,"regsiter32_file");
        drive("CLK",0); drive("RegWEn",1); drive("AddrD",1); drive("DataD",10); pulse("CLK");
        drive("AddrD",31); drive("DataD",0xffffffffL); pulse("CLK");
        drive("AddrD",0); drive("DataD",0x12345678); pulse("CLK");
        drive("RegWEn",0); drive("AddrD",2); drive("DataD",11); pulse("CLK");
        drive("AddrA",1); drive("AddrB",31); settle(); expect("DataA",10); expect("DataB",0xffffffffL);
        drive("AddrA",0); drive("AddrB",2); settle(); expect("DataA",0); expect("DataB",0);
        System.out.println("PASS Register file: write x1/x31, ignore x0 and disabled write");

        open(project,file,"Data_Memory");
        drive("Clk",0); drive("Address",20); drive("Write_Data",0xdeadbeefL); drive("Func3",2); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); settle(); expect("Read_Data",0xdeadbeefL);
        drive("Func3",0); settle(); expect("Read_Data",0xffffffefL);
        drive("Func3",4); settle(); expect("Read_Data",0xef);
        drive("Func3",1); settle(); expect("Read_Data",0xffffbeefL);
        drive("Address",21); drive("Write_Data",0xaa); drive("Func3",0); drive("Write_en",1); pulse("Clk");
        drive("Write_en",0); drive("Address",20); drive("Func3",2); settle(); expect("Read_Data",0xdeadaaefL);
        System.out.println("PASS Data memory: word, signed/unsigned byte, signed half, byte-lane store");

        open(project,file,"Program_Counter");
        drive("Clock",0); drive("Reset",1); settle(); expect("PC",0);
        drive("Reset",0); drive("NextPC",4); pulse("Clock"); expect("PC",4); expect("PC_Plus4",8);
        drive("NextPC",8); pulse("Clock"); expect("PC",8);
        drive("NextPC",0x40); pulse("Clock"); expect("PC",0x40); expect("PC_Plus4",0x44);
        System.out.println("PASS PC: reset, +4 stepping, redirected target");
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
