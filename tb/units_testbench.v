`timescale 1ns/1ps
module units_testbench;
    reg clk=0, reset=1;
    always #5 clk=~clk;
    reg [4:0] rs1,rs2,exrd,wbrd;
    reg use1,use2,exwen,exload,wbwen;
    wire [1:0] fa,fb;
    forwarding_unit forwarding(rs1,rs2,use1,use2,exwen,exload,exrd,wbwen,wbrd,fa,fb);
    reg idvalid,exvalid;
    wire stall;
    hazard_detection hd(idvalid,use1,use2,rs1,rs2,exvalid,exload,exrd,stall);
    reg [31:0] fetch_pc=32'h20, fetch_inst=32'hfe000ee3; // beq x0,x0,-4
    reg update_valid=0,update_taken=0;
    wire [31:0] pred;
    wire taken;
    branch_predictor bp(clk,reset,fetch_pc,fetch_inst,pred,taken,update_valid,fetch_pc,update_taken);
    task forwards(input [1:0] a,b);
        #1;
        if(fa!==a || fb!==b) $fatal(1,"Forwarding got %b,%b expected %b,%b",fa,fb,a,b);
    endtask
    task check_stall(input expected);
        #1; if(stall!==expected) $fatal(1,"Stall got %b expected %b",stall,expected);
    endtask
    task counter(input outcome,input [1:0] expected);
        @(negedge clk); update_valid=1; update_taken=outcome;
        @(posedge clk); #1;
        if(bp.counters[8]!==expected || taken!==expected[1] ||
           pred!==(expected[1] ? 32'h1c : 32'h24))
            $fatal(1,"Counter=%b next=%h expected=%b",bp.counters[8],pred,expected);
        $display("PASS predictor outcome=%b state=%b predicted PC=%h",outcome,expected,pred);
    endtask
    initial begin
        rs1=5; rs2=5; exrd=5; wbrd=5;
        use1=1; use2=1; exwen=1; exload=0; wbwen=1; idvalid=1; exvalid=1;
        $display("Forwarding and hazard logic");
        #1; forwards(2,2); // EX/MEM more recent than MEM/WB
        exwen=0; forwards(1,1);
        exwen=1; exload=1; forwards(0,0); check_stall(1);
        use1=0; use2=0; check_stall(0); forwards(0,0);
        use1=1; use2=1; exrd=0; rs1=0; rs2=0; check_stall(0); forwards(0,0);
        rs1=5; rs2=5; exrd=5; idvalid=0; check_stall(0);
        idvalid=1; exvalid=0; check_stall(0);
        $display("PASS priority, load exclusion, source use, invalid-stage and x0 checks");
        @(negedge clk); reset=0; #1;
        if(bp.counters[8]!==2'b01 || taken!==0 || pred!==32'h24)
            $fatal(1,"Predictor reset");
        counter(1,2'b10); counter(1,2'b11); counter(1,2'b11);
        counter(0,2'b10); counter(0,2'b01); counter(0,2'b00); counter(0,2'b00);
        @(negedge clk); update_valid=0;
        fetch_inst=32'h0080006f; #1;
        if(pred!==32'h28 || taken!==1) $fatal(1,"JAL target");
        fetch_inst=32'h00008067; #1;
        if(pred!==32'h24 || taken!==0) $fatal(1,"JALR prediction");
        $display("*** ALL UNIT TESTS PASSED ***");
        $finish;
    end
endmodule
