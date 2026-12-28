// Choose the newest available value for each EX source register.
// 00 = ID/EX operand, 10 = EX/MEM, 01 = MEM/WB.
module forwarding_unit(
    input [4:0] rs1, rs2,
    input use_rs1, use_rs2,
    input ex_mem_write, ex_mem_is_load,
    input [4:0] ex_mem_rd,
    input mem_wb_write,
    input [4:0] mem_wb_rd,
    output reg [1:0] forward_a, forward_b
);
    always @(*) begin
        forward_a = 0;
        forward_b = 0;
        if (use_rs1 && rs1 != 0) begin
            if (ex_mem_write && ex_mem_rd == rs1)
                forward_a = ex_mem_is_load ? 2'b00 : 2'b10;
            else if (mem_wb_write && mem_wb_rd == rs1)
                forward_a = 2'b01;
        end
        if (use_rs2 && rs2 != 0) begin
            if (ex_mem_write && ex_mem_rd == rs2)
                forward_b = ex_mem_is_load ? 2'b00 : 2'b10;
            else if (mem_wb_write && mem_wb_rd == rs2)
                forward_b = 2'b01;
        end
    end
endmodule
