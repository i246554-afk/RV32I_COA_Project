// In-order five-stage RV32I teaching processor: IF, ID, EX, MEM, WB.
// Valid bits suppress all effects of bubbles and flushed instructions.
module rv32i_pipeline #(
    parameter PROGRAM_FILE = "programs/original.hex",
    parameter DYNAMIC_PREDICTOR = 1
)(
    input clk, reset,
    output [31:0] pc_out, instruction_out, alu_result_out,
    output stall, flush
);
    // IF
    wire [31:0] pc, inst, predicted_next_pc, next_pc;
    wire predicted_taken;
    program_counter pc_unit(clk, reset, next_pc, pc);
    instruction_memory #(.PROGRAM_FILE(PROGRAM_FILE)) imem(pc, inst);
    assign pc_out = pc;
    assign instruction_out = inst;

    // IF/ID: instruction and the exact prediction made at fetch.
    reg if_id_valid;
    reg [31:0] if_id_pc, if_id_inst, if_id_pred;
    wire [4:0] id_rs1 = if_id_inst[19:15];
    wire [4:0] id_rs2 = if_id_inst[24:20];
    wire [4:0] id_rd = if_id_inst[11:7];
    wire id_use_rs1, id_use_rs2, id_reg_write, id_mem_write, id_unsigned;
    wire id_a_sel, id_b_sel;
    wire [2:0] id_imm_sel;
    wire [3:0] id_alu_sel;
    wire [1:0] id_wb_sel;
    wire [31:0] id_imm, rf_a, rf_b, id_a, id_b;
    wire unused_pc_sel;

    source_usage sources(if_id_inst[6:0], id_use_rs1, id_use_rs2);
    control_unit decode(
        .instruction(if_id_inst), .branch_equal(1'b0), .branch_less(1'b0),
        .pc_sel(unused_pc_sel), .imm_sel(id_imm_sel), .reg_write(id_reg_write),
        .unsigned_compare(id_unsigned), .a_sel(id_a_sel), .b_sel(id_b_sel),
        .alu_sel(id_alu_sel), .mem_write(id_mem_write), .wb_sel(id_wb_sel)
    );
    immediate_generator imm_gen(if_id_inst, id_imm_sel, id_imm);

    // ID/EX: source values, IDs, immediate, instruction, PC and control.
    reg id_ex_valid;
    reg [31:0] id_ex_pc, id_ex_inst, id_ex_pred, id_ex_a, id_ex_b, id_ex_imm;
    reg [4:0] id_ex_rs1, id_ex_rs2, id_ex_rd;
    reg id_ex_use_rs1, id_ex_use_rs2, id_ex_reg_write, id_ex_mem_write;
    reg id_ex_unsigned, id_ex_a_sel, id_ex_b_sel;
    reg [3:0] id_ex_alu_sel;
    reg [1:0] id_ex_wb_sel;
    wire ex_is_load = id_ex_reg_write && id_ex_wb_sel == 0;

    // EX/MEM: completed ALU work, forwarded store data and remaining control.
    reg ex_mem_valid, ex_mem_reg_write, ex_mem_mem_write;
    reg [31:0] ex_mem_pc, ex_mem_inst, ex_mem_alu, ex_mem_store;
    reg [4:0] ex_mem_rd;
    reg [1:0] ex_mem_wb_sel;
    wire ex_mem_is_load = ex_mem_wb_sel == 0;

    // MEM/WB: final write-back value, destination, retirement metadata.
    reg mem_wb_valid, mem_wb_reg_write;
    reg [4:0] mem_wb_rd;
    reg [31:0] mem_wb_pc, mem_wb_inst, mem_wb_value;
    wire wb_write = mem_wb_valid && mem_wb_reg_write && !reset;
    register_file registers(
        .clk(clk), .reset(reset), .reg_write(wb_write),
        .read_addr1(id_rs1), .read_addr2(id_rs2), .write_addr(mem_wb_rd),
        .write_data(mem_wb_value), .read_data1(rf_a), .read_data2(rf_b)
    );
    // WB-to-ID bypass: an instruction in ID and producer in WB share an edge.
    assign id_a = (wb_write && mem_wb_rd != 0 && mem_wb_rd == id_rs1) ? mem_wb_value : rf_a;
    assign id_b = (wb_write && mem_wb_rd != 0 && mem_wb_rd == id_rs2) ? mem_wb_value : rf_b;

    // EX: forwarding is BEFORE operand muxes and also serves branches/stores.
    wire [1:0] forward_a, forward_b;
    wire [31:0] ex_mem_forward = ex_mem_wb_sel == 2 ? ex_mem_pc + 4 : ex_mem_alu;
    forwarding_unit forwarding(
        id_ex_rs1, id_ex_rs2, id_ex_use_rs1, id_ex_use_rs2,
        ex_mem_valid && ex_mem_reg_write, ex_mem_is_load, ex_mem_rd,
        mem_wb_valid && mem_wb_reg_write, mem_wb_rd, forward_a, forward_b
    );
    wire [31:0] ex_a = forward_a == 2 ? ex_mem_forward :
                       forward_a == 1 ? mem_wb_value : id_ex_a;
    wire [31:0] ex_b = forward_b == 2 ? ex_mem_forward :
                       forward_b == 1 ? mem_wb_value : id_ex_b;
    wire [31:0] alu_a = id_ex_a_sel ? id_ex_pc : ex_a;
    wire [31:0] alu_b = id_ex_b_sel ? id_ex_imm : ex_b;
    wire [31:0] ex_result;
    alu main_alu(alu_a, alu_b, id_ex_alu_sel, ex_result);
    assign alu_result_out = ex_result;

    wire ex_equal, ex_less, ex_taken;
    branch_comparator branch_check(ex_a, ex_b, id_ex_unsigned, ex_equal, ex_less);
    branch_decision branch_control(id_ex_inst, ex_equal, ex_less, ex_taken);
    wire [31:0] ex_target = id_ex_inst[6:0] == 7'b1100111 ?
                           {ex_result[31:1], 1'b0} : ex_result;
    wire [31:0] actual_next_pc = ex_taken ? ex_target : id_ex_pc + 4;
    // Compare full addresses, not just direction (JALR target may differ).
    assign flush = id_ex_valid && (actual_next_pc != id_ex_pred) && !reset;
    wire ex_branch = id_ex_inst[6:0] == 7'b1100011 &&
                     (id_ex_inst[14:12] <= 1 || id_ex_inst[14:12] >= 4);
    branch_predictor #(.DYNAMIC(DYNAMIC_PREDICTOR)) predictor(
        clk, reset, pc, inst, predicted_next_pc, predicted_taken,
        id_ex_valid && ex_branch, id_ex_pc, ex_taken
    );

    hazard_detection hazards(
        if_id_valid, id_use_rs1, id_use_rs2, id_rs1, id_rs2,
        id_ex_valid, ex_is_load, id_ex_rd, stall
    );
    // Older redirect takes priority over a younger data interlock.
    assign next_pc = flush ? actual_next_pc : stall ? pc : predicted_next_pc;

    // MEM
    wire [31:0] mem_data;
    data_memory dmem(
        clk, ex_mem_valid && ex_mem_mem_write && !reset,
        ex_mem_inst[14:12], ex_mem_alu, ex_mem_store, mem_data
    );
    wire [31:0] mem_value = ex_mem_wb_sel == 0 ? mem_data :
                            ex_mem_wb_sel == 2 ? ex_mem_pc + 4 : ex_mem_alu;

    // Pipeline registers: all sequential movement is on the rising edge.
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            if_id_valid <= 0; if_id_pc <= 0; if_id_inst <= 0; if_id_pred <= 0;
            id_ex_valid <= 0; id_ex_pc <= 0; id_ex_inst <= 0; id_ex_pred <= 0;
            id_ex_a <= 0; id_ex_b <= 0; id_ex_imm <= 0;
            id_ex_rs1 <= 0; id_ex_rs2 <= 0; id_ex_rd <= 0;
            id_ex_use_rs1 <= 0; id_ex_use_rs2 <= 0; id_ex_reg_write <= 0;
            id_ex_mem_write <= 0; id_ex_unsigned <= 0; id_ex_a_sel <= 0;
            id_ex_b_sel <= 0; id_ex_alu_sel <= 0; id_ex_wb_sel <= 0;
            ex_mem_valid <= 0; ex_mem_reg_write <= 0; ex_mem_mem_write <= 0;
            ex_mem_pc <= 0; ex_mem_inst <= 0; ex_mem_alu <= 0;
            ex_mem_store <= 0; ex_mem_rd <= 0; ex_mem_wb_sel <= 0;
            mem_wb_valid <= 0; mem_wb_reg_write <= 0; mem_wb_rd <= 0;
            mem_wb_pc <= 0; mem_wb_inst <= 0; mem_wb_value <= 0;
        end else begin
            // Older instructions always advance, even during stall/flush.
            mem_wb_valid <= ex_mem_valid; mem_wb_reg_write <= ex_mem_reg_write;
            mem_wb_rd <= ex_mem_rd; mem_wb_pc <= ex_mem_pc;
            mem_wb_inst <= ex_mem_inst; mem_wb_value <= mem_value;

            ex_mem_valid <= id_ex_valid; ex_mem_reg_write <= id_ex_reg_write;
            ex_mem_mem_write <= id_ex_mem_write; ex_mem_pc <= id_ex_pc;
            ex_mem_inst <= id_ex_inst; ex_mem_alu <= ex_result;
            ex_mem_store <= ex_b; ex_mem_rd <= id_ex_rd; ex_mem_wb_sel <= id_ex_wb_sel;

            if (flush) begin
                // Kill the two younger instructions in ID and IF.
                if_id_valid <= 0;
                id_ex_valid <= 0;
            end else if (stall) begin
                // IF/ID holds its old contents; inject exactly one EX bubble.
                id_ex_valid <= 0;
            end else begin
                if_id_valid <= 1; if_id_pc <= pc; if_id_inst <= inst;
                if_id_pred <= predicted_next_pc;

                id_ex_valid <= if_id_valid; id_ex_pc <= if_id_pc;
                id_ex_inst <= if_id_inst; id_ex_pred <= if_id_pred;
                id_ex_a <= id_a; id_ex_b <= id_b; id_ex_imm <= id_imm;
                id_ex_rs1 <= id_rs1; id_ex_rs2 <= id_rs2; id_ex_rd <= id_rd;
                id_ex_use_rs1 <= id_use_rs1; id_ex_use_rs2 <= id_use_rs2;
                id_ex_reg_write <= id_reg_write; id_ex_mem_write <= id_mem_write;
                id_ex_unsigned <= id_unsigned; id_ex_a_sel <= id_a_sel;
                id_ex_b_sel <= id_b_sel; id_ex_alu_sel <= id_alu_sel; id_ex_wb_sel <= id_wb_sel;
            end
        end
    end
endmodule
