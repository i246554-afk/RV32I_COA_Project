`timescale 1ns/1ps
// Compare both pipeline modes against single-cycle retirement order and final
// state, then compare memory signatures against independent expected values.
module pipeline_testbench #(
    parameter PROGRAM = "programs/isa.hex",
    parameter EXPECTED = "programs/isa.expected",
    parameter TRACE = "results/isa.vcd",
    parameter TRACE_TEXT = "results/isa-retire.txt",
    parameter [31:0] DONE_PC = 32'h230,
    parameter EXPECTED_STALLS = -1,
    parameter CHECK_BENEFIT = 0
);
    reg clk=0, reset=1;
    always #5 clk=~clk;
    wire [31:0] sc_pc, sc_inst, sc_alu, dy_pc, dy_inst, dy_alu, st_pc, st_inst, st_alu;
    wire dy_stall, dy_flush, st_stall, st_flush;
    rv32i_processor #(.PROGRAM_FILE(PROGRAM)) sc(clk,reset,sc_pc,sc_inst,sc_alu);
    rv32i_pipeline #(.PROGRAM_FILE(PROGRAM),.DYNAMIC_PREDICTOR(1)) dy(clk,reset,dy_pc,dy_inst,dy_alu,dy_stall,dy_flush);
    rv32i_pipeline #(.PROGRAM_FILE(PROGRAM),.DYNAMIC_PREDICTOR(0)) st(clk,reset,st_pc,st_inst,st_alu,st_stall,st_flush);

    reg [63:0] sc_trace[0:511], dy_trace[0:511], st_trace[0:511];
    integer trace_fd;
    integer cycles=0, sc_count=0, dy_count=0, st_count=0;
    integer sc_cycles=0, dy_cycles=0, st_cycles=0;
    integer dy_stalls=0, st_stalls=0, dy_flushes=0, st_flushes=0;
    integer dy_branches=0, st_branches=0, dy_misses=0, st_misses=0;
    integer fwd_ex=0, fwd_wb=0;
    reg sc_done=0, dy_done=0, st_done=0;
    always @(posedge clk) if (!reset) begin
        cycles=cycles+1;
        if (!sc_done) begin
            $fdisplay(trace_fd,"%08h %08h %08h %08h %0d",sc_pc,sc_inst,sc_alu,sc.write_back_data,sc.reg_write && sc_inst[11:7]!=0);
            sc_trace[sc_count]={sc_pc,sc_inst}; sc_count=sc_count+1;
            if (sc_pc==DONE_PC) begin sc_done=1; sc_cycles=cycles; end
        end
        if (!dy_done) begin
            if (dy_stall && !dy_flush) dy_stalls=dy_stalls+1;
            if (dy_flush) dy_flushes=dy_flushes+1;
            if (dy.id_ex_valid && dy.ex_branch) begin
                dy_branches=dy_branches+1; if(dy_flush) dy_misses=dy_misses+1;
            end
            if (dy.id_ex_valid && (dy.forward_a==2 || dy.forward_b==2)) fwd_ex=fwd_ex+1;
            if (dy.id_ex_valid && (dy.forward_a==1 || dy.forward_b==1)) fwd_wb=fwd_wb+1;
            if (dy.mem_wb_valid) begin
                dy_trace[dy_count]={dy.mem_wb_pc,dy.mem_wb_inst}; dy_count=dy_count+1;
                if (dy.mem_wb_pc==DONE_PC) begin dy_done=1; dy_cycles=cycles; end
            end
        end
        if (!st_done) begin
            if (st_stall && !st_flush) st_stalls=st_stalls+1;
            if (st_flush) st_flushes=st_flushes+1;
            if (st.id_ex_valid && st.ex_branch) begin
                st_branches=st_branches+1; if(st_flush) st_misses=st_misses+1;
            end
            if (st.mem_wb_valid) begin
                st_trace[st_count]={st.mem_wb_pc,st.mem_wb_inst}; st_count=st_count+1;
                if (st.mem_wb_pc==DONE_PC) begin st_done=1; st_cycles=cycles; end
            end
        end
        if (cycles>=500) $fatal(1,"Timeout: terminal address not retired");
    end

    // Explicit cycle-level check: when an interlock is asserted the fetch
    // address and ID instruction hold, and EX becomes invalid at next edge.
    reg [31:0] saved_pc, saved_id;
    always @(posedge clk) if (!reset) begin
        if (dy_stall && !dy_flush) begin
            saved_pc=dy_pc; saved_id=dy.if_id_inst;
            #1;
            if (dy_pc!==saved_pc || dy.if_id_inst!==saved_id || dy.id_ex_valid!==0)
                $fatal(1,"Load-use hold/bubble failed");
        end else if (dy_flush) begin
            saved_pc=dy.actual_next_pc;
            #1;
            if (dy_pc!==saved_pc || dy.if_id_valid!==0 || dy.id_ex_valid!==0)
                $fatal(1,"Redirect/flush failed");
        end
    end

    function [31:0] sc_word(input integer a);
        sc_word={sc.dmem.memory[a+3],sc.dmem.memory[a+2],sc.dmem.memory[a+1],sc.dmem.memory[a]};
    endfunction
    function [31:0] dy_word(input integer a);
        dy_word={dy.dmem.memory[a+3],dy.dmem.memory[a+2],dy.dmem.memory[a+1],dy.dmem.memory[a]};
    endfunction
    function [31:0] st_word(input integer a);
        st_word={st.dmem.memory[a+3],st.dmem.memory[a+2],st.dmem.memory[a+1],st.dmem.memory[a]};
    endfunction
    integer i, fd, n, a, signatures;
    reg [31:0] value;
    reg [1023:0] line;
    initial begin
        trace_fd=$fopen(TRACE_TEXT,"w");
        if(trace_fd==0) $fatal(1,"Cannot open trace file");
        `ifndef MODELSIM
        $dumpfile(TRACE); $dumpvars(0,pipeline_testbench);
        `endif
        #12; reset=0;
        wait(sc_done && dy_done && st_done);
        @(negedge clk); // all nonblocking writes have settled
        if (sc_count!=dy_count || sc_count!=st_count)
            $fatal(1,"Different retirement counts: %0d %0d %0d",sc_count,dy_count,st_count);
        for(i=0;i<sc_count;i=i+1)
            if(sc_trace[i]!==dy_trace[i] || sc_trace[i]!==st_trace[i])
                $fatal(1,"Retirement mismatch %0d: sc=%h dy=%h st=%h",i,sc_trace[i],dy_trace[i],st_trace[i]);
        for(i=0;i<32;i=i+1)
            if(sc.registers.registers[i]!==dy.registers.registers[i] ||
               sc.registers.registers[i]!==st.registers.registers[i])
                $fatal(1,"Register mismatch x%0d",i);
        for(i=0;i<4096;i=i+1)
            if(sc.dmem.memory[i]!==dy.dmem.memory[i] || sc.dmem.memory[i]!==st.dmem.memory[i])
                $fatal(1,"Memory mismatch byte %0d",i);
        fd=$fopen(EXPECTED,"r");
        if(fd==0) $fatal(1,"Cannot open %s",EXPECTED);
        signatures=0;
        while(!$feof(fd)) begin
            n=$fgets(line,fd);
            if(n>0 && $sscanf(line,"%h %h",a,value)==2) begin
                if(sc_word(a)!==value || dy_word(a)!==value || st_word(a)!==value)
                    $fatal(1,"Signature [%h] actual sc=%h dy=%h st=%h expected=%h",a,sc_word(a),dy_word(a),st_word(a),value);
                signatures=signatures+1;
                $display("PASS signature [%03h] = %08h",a,value);
            end
        end
        $fclose(fd);
        $fclose(trace_fd);
        if(signatures==0) $fatal(1,"No signatures checked");
        if(EXPECTED_STALLS>=0 && (dy_stalls!=EXPECTED_STALLS || st_stalls!=EXPECTED_STALLS))
            $fatal(1,"Unexpected load-use stall count: dynamic=%0d static=%0d",dy_stalls,st_stalls);
        if(fwd_ex==0 || fwd_wb==0) $fatal(1,"Forwarding paths not exercised");
        if(CHECK_BENEFIT && !(dy_misses<st_misses && dy_cycles<st_cycles))
            $fatal(1,"Dynamic predictor did not improve the directed loop");
        $display("PASS: %0d signatures, identical retirement trace (%0d instructions), all 32 registers and 4096 RAM bytes",signatures,sc_count);
        $display("Single-cycle cycles=%0d",sc_cycles);
        $display("Dynamic cycles=%0d stalls=%0d redirects=%0d conditional branches=%0d mispredictions=%0d",dy_cycles,dy_stalls,dy_flushes,dy_branches,dy_misses);
        $display("Static cycles=%0d stalls=%0d redirects=%0d conditional branches=%0d mispredictions=%0d",st_cycles,st_stalls,st_flushes,st_branches,st_misses);
        $display("Forwarding EX/MEM events=%0d MEM/WB events=%0d",fwd_ex,fwd_wb);
        $display("*** ALL PIPELINE TESTS PASSED ***");
        $finish;
    end
endmodule

module hazard_testbench;
    pipeline_testbench #(
        .PROGRAM("programs/hazards.hex"), .EXPECTED("programs/hazards.expected"),
        .TRACE("results/hazards.vcd"), .TRACE_TEXT("results/hazards-retire.txt"), .DONE_PC(32'h88),
        .EXPECTED_STALLS(3), .CHECK_BENEFIT(1)
    ) test();
endmodule
