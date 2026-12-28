
module branch_decision(
    input [31:0] instruction,
    input equal, less_than,
    output reg taken
);
    always @(*) begin
        taken = 0;
        case (instruction[6:0])
            7'b1100011: case (instruction[14:12])
                3'b000: taken = equal;
                3'b001: taken = !equal;
                3'b100, 3'b110: taken = less_than;
                3'b101, 3'b111: taken = !less_than;
                default: taken = 0;
            endcase
            7'b1101111: taken = 1;
            7'b1100111: taken = instruction[14:12] == 0;
            default: taken = 0;
        endcase
    end
endmodule
