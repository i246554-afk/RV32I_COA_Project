// 16-entry, PC-indexed 2-bit saturating branch history table.
// 00 strong NT, 01 weak NT (reset), 10 weak T, 11 strong T.
// Branch and JAL targets are calculated directly from instruction immediates;
// JALR predicts fall-through, with target resolved from a forwarded rs1 in EX.
module branch_predictor #(parameter DYNAMIC = 1) (
    input clk, reset,
    input [31:0] fetch_pc, fetch_inst,
    output reg [31:0] predicted_next_pc,
    output predicted_taken,
    input update_valid,
    input [31:0] update_pc,
    input update_taken
);
    reg [1:0] counters [0:15];
    integer i;
    wire [31:0] b_imm = {{19{fetch_inst[31]}}, fetch_inst[31], fetch_inst[7],
                         fetch_inst[30:25], fetch_inst[11:8], 1'b0};
    wire [31:0] j_imm = {{11{fetch_inst[31]}}, fetch_inst[31], fetch_inst[19:12],
                         fetch_inst[20], fetch_inst[30:21], 1'b0};
    // DYNAMIC=0 uses always-not-taken conditional prediction for comparison.
    assign predicted_taken =
        (fetch_inst[6:0] == 7'b1101111) ||
        (fetch_inst[6:0] == 7'b1100011 &&
         (fetch_inst[14:12] == 0 || fetch_inst[14:12] == 1 || fetch_inst[14:12] >= 4)
         && DYNAMIC && counters[fetch_pc[5:2]][1]);

    always @(*) begin
        predicted_next_pc = fetch_pc + 4;
        if (predicted_taken) begin
            if (fetch_inst[6:0] == 7'b1101111) predicted_next_pc = fetch_pc + j_imm;
            else predicted_next_pc = fetch_pc + b_imm;
        end
    end

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            for (i=0; i<16; i=i+1) counters[i] <= 2'b01;
        end else if (update_valid && DYNAMIC) begin
            if (update_taken && counters[update_pc[5:2]] != 2'b11)
                counters[update_pc[5:2]] <= counters[update_pc[5:2]] + 1'b1;
            else if (!update_taken && counters[update_pc[5:2]] != 2'b00)
                counters[update_pc[5:2]] <= counters[update_pc[5:2]] - 1'b1;
        end
    end
endmodule
