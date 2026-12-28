`timescale 1ns/1ps

module original_testbench;
    reg clk;
    reg reset;
    wire [31:0] pc;
    wire [31:0] instruction;
    wire [31:0] alu_result;
    integer errors;
    integer i;

    `ifdef ORIGINAL_PIPELINE
    rv32i_pipeline dut(
    `else
    rv32i_processor dut(
    `endif
        .clk(clk), .reset(reset),
        .pc_out(pc), .instruction_out(instruction),
  .alu_result_out(alu_result)
    );

    always #5 clk = ~clk;

    task check_reg;
        input [4:0] r;
        input [31:0] exp;
        begin
            if (dut.registers.registers[r] !== exp) begin
                errors = errors + 1;
                $display("FAIL x%0d = %h, expected %h", r, dut.registers.registers[r], exp);
            end
        end
    endtask

    task check_mem;
        input [31:0] a;
        input [31:0] exp;
        reg [31:0] w;
        begin
            w = {dut.dmem.memory[a+3], dut.dmem.memory[a+2], dut.dmem.memory[a+1], dut.dmem.memory[a]};
            if (w !== exp) begin
                errors = errors + 1;
                $display("FAIL DMEM[%0d] = %h, expected %h", a, w, exp);
            end
        end
    endtask

    initial begin
        `ifndef MODELSIM
        `ifdef ORIGINAL_PIPELINE
        $dumpfile("results/original_pipeline.vcd");
        `else
        $dumpfile("results/original.vcd");
        `endif
        $dumpvars(0, original_testbench);
        `endif
        errors = 0;
        clk = 1'b0;
        reset = 1'b1;
        #12;
        reset = 1'b0;

        `ifndef ORIGINAL_PIPELINE
        // SUB check: x8 = x2 - x1 = 20 - 10 = 10 (x8 is overwritten later)
        #88;
        check_reg(8, 32'h0000000A);
        if (dut.registers.registers[8] === 32'h0000000A)
            $display("PASS: SUB x8 = 10");

        #912;
        `else
        #1500;
        `endif

        for (i = 0; i < 32; i = i + 1)
            $display("x%0d = %h", i, dut.registers.registers[i]);

        check_reg(0,  32'h00000000);
        check_reg(1,  32'h000000C0);
        check_reg(2,  32'h000000C8);
        check_reg(3,  32'h0000001E);
        check_reg(4,  32'h0000001E);
        check_reg(5,  32'hFFFFFFF0);
        check_reg(6,  32'h00000020);
        check_reg(7,  32'h00000001);
        check_reg(8,  32'h00000055);
        check_reg(9,  32'h0000001E);
        check_reg(10, 32'h0000001E);
        check_reg(11, 32'h00000014);
        check_reg(12, 32'h00000003);
        check_reg(13, 32'h00000050);
        check_reg(14, 32'h0000000A);
        check_reg(15, 32'hFFFFFFF0);
        check_reg(16, 32'hFFFFFFFC);
        check_reg(17, 32'h0000000F);
        check_reg(18, 32'h00000001);
        check_reg(19, 32'h00000000);
        check_reg(20, 32'h000000A0);
        check_reg(21, 32'h0000000E);
        check_reg(22, 32'h0000000F);
        check_reg(23, 32'h00000005);
        check_reg(24, 32'h00000001);
        check_reg(25, 32'h00000001);
        check_reg(26, 32'h12345000);
        check_reg(27, 32'h00001070);
        check_reg(28, 32'hFFFFFFFF);
        check_reg(29, 32'hFFFFFFFF);
        check_reg(30, 32'h000000FF);
        check_reg(31, 32'h0000FFF0);

        check_mem(0, 32'h0000001E);
        check_mem(4, 32'h000000FF);
        check_mem(8, 32'h0000FFF0);

        if (pc !== 32'h000000CC) begin
            errors = errors + 1;
            $display("FAIL final PC = %h, expected 000000cc", pc);
        end

        if (errors == 0)
            $display("*** ALL TESTS PASSED ***");
        else
            $fatal(1, "*** %0d TEST(S) FAILED ***", errors);

        $finish;
    end
endmodule
