// Distinguish real register operands from immediate bits in the same fields.
module source_usage(input [6:0] opcode, output reg use_rs1, use_rs2);
    always @(*) begin
        use_rs1 = 0;
        use_rs2 = 0;
        case (opcode)
            7'b0110011, 7'b0100011, 7'b1100011: begin
                use_rs1 = 1;
                use_rs2 = 1;
            end
            7'b0010011, 7'b0000011, 7'b1100111: use_rs1 = 1;
            default: begin end
        endcase
    end
endmodule
