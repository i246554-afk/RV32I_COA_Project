module rv32i_processor #(parameter PROGRAM_FILE = "programs/original.hex") (
    input clk,
    input reset,
    output [31:0] pc_out,
    output [31:0] instruction_out,
    output [31:0] alu_result_out
);
    wire [31:0] pc;
    wire [31:0] next_pc;
    wire [31:0] instruction;
    wire [31:0] read_data1;
    wire [31:0] read_data2;
    wire [31:0] immediate;
    wire [31:0] alu_a;
    wire [31:0] alu_b;
    wire [31:0] alu_result;
    wire [31:0] memory_data;
    wire [31:0] write_back_data;
    wire [31:0] pc_plus_four;
    wire branch_equal;
    wire branch_less;

    wire pc_sel;
    wire [2:0] imm_sel;
    wire reg_write;
    wire unsigned_compare;
    wire a_sel;
    wire b_sel;
    wire [3:0] alu_sel;
    wire mem_write;
    wire [1:0] wb_sel;

    assign pc_plus_four = pc + 32'd4;
    assign alu_a = a_sel ? pc : read_data1;
    assign alu_b = b_sel ? immediate : read_data2;
    assign next_pc = pc_sel ? ((instruction[6:0] == 7'b1100111) ? {alu_result[31:1], 1'b0} : alu_result) : pc_plus_four;

    assign write_back_data = (wb_sel == 2'b00) ? memory_data :
                             (wb_sel == 2'b01) ? alu_result :
                             (wb_sel == 2'b10) ? pc_plus_four : 32'b0;

    assign pc_out = pc;
    assign instruction_out = instruction;
    assign alu_result_out = alu_result;

    program_counter pc_unit(
        .clk(clk), .reset(reset), .next_pc(next_pc), .pc(pc)
    );

    instruction_memory #(.PROGRAM_FILE(PROGRAM_FILE)) imem(
        .address(pc), .instruction(instruction)
    );

    register_file registers(
        .clk(clk), .reset(reset), .reg_write(reg_write && !reset),
        .read_addr1(instruction[19:15]),
        .read_addr2(instruction[24:20]),
        .write_addr(instruction[11:7]),
        .write_data(write_back_data),
        .read_data1(read_data1), .read_data2(read_data2)
    );

    immediate_generator imm_gen(
        .instruction(instruction), .imm_sel(imm_sel), .immediate(immediate)
    );

    branch_comparator branch_check(
        .a(read_data1), .b(read_data2),
        .unsigned_compare(unsigned_compare),
        .equal(branch_equal), .less_than(branch_less)
    );

    alu main_alu(
        .a(alu_a), .b(alu_b), .alu_sel(alu_sel), .result(alu_result)
    );

    data_memory dmem(
        .clk(clk), .mem_write(mem_write && !reset),
        .funct3(instruction[14:12]), .address(alu_result),
        .write_data(read_data2), .read_data(memory_data)
    );

    control_unit control(
        .instruction(instruction),
        .branch_equal(branch_equal), .branch_less(branch_less),
        .pc_sel(pc_sel), .imm_sel(imm_sel), .reg_write(reg_write),
        .unsigned_compare(unsigned_compare), .a_sel(a_sel), .b_sel(b_sel),
        .alu_sel(alu_sel), .mem_write(mem_write), .wb_sel(wb_sel)
    );
endmodule
