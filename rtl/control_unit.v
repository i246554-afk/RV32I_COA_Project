module control_unit(
    input [31:0] instruction,
    input branch_equal,
    input branch_less,
    output pc_sel,
    output reg [2:0] imm_sel,
    output reg reg_write,
    output unsigned_compare,
    output reg a_sel,
    output reg b_sel,
    output reg [3:0] alu_sel,
    output reg mem_write,
    output reg [1:0] wb_sel
);
    wire [6:0] opcode = instruction[6:0];
    wire [2:0] funct3 = instruction[14:12];
    wire funct7_bit5 = instruction[30];

    assign unsigned_compare = (opcode == 7'b1100011) && funct3[1];
    branch_decision next_pc_control(instruction, branch_equal, branch_less, pc_sel);

    always @(*) begin
        imm_sel = 3'b000;
        reg_write = 1'b0;
        a_sel = 1'b0;
        b_sel = 1'b0;
        alu_sel = 4'b0000;
        mem_write = 1'b0;
        wb_sel = 2'b01;

        case (opcode)
            7'b0110011: begin // R-type
                reg_write = 1'b1;
                case (funct3)
                    3'b000: alu_sel = funct7_bit5 ? 4'b0001 : 4'b0000;
                    3'b001: alu_sel = 4'b0010;
                    3'b010: alu_sel = 4'b0011;
                    3'b011: alu_sel = 4'b0100;
                    3'b100: alu_sel = 4'b0101;
                    3'b101: alu_sel = funct7_bit5 ? 4'b0111 : 4'b0110;
                    3'b110: alu_sel = 4'b1000;
                    3'b111: alu_sel = 4'b1001;
                    default: alu_sel = 4'b0000;
                endcase
            end

            7'b0010011: begin // I-type ALU
                reg_write = 1'b1;
                b_sel = 1'b1;
                imm_sel = 3'b000;
                case (funct3)
                    3'b000: alu_sel = 4'b0000;
                    3'b010: alu_sel = 4'b0011;
                    3'b011: alu_sel = 4'b0100;
                    3'b100: alu_sel = 4'b0101;
                    3'b110: alu_sel = 4'b1000;
                    3'b111: alu_sel = 4'b1001;
                    3'b001: alu_sel = 4'b0010;
                    3'b101: alu_sel = funct7_bit5 ? 4'b0111 : 4'b0110;
                    default: alu_sel = 4'b0000;
                endcase
            end

            7'b0000011: begin // Loads
                reg_write = 1'b1;
                b_sel = 1'b1;
                imm_sel = 3'b000;
                alu_sel = 4'b0000;
                wb_sel = 2'b00;
            end

            7'b0100011: begin // Stores
                b_sel = 1'b1;
                imm_sel = 3'b001;
                alu_sel = 4'b0000;
                mem_write = 1'b1;
            end

            7'b1100011: begin // Branches
                a_sel = 1'b1;
                b_sel = 1'b1;
                imm_sel = 3'b010;
                alu_sel = 4'b0000;
            end

            7'b1101111: begin // JAL
                imm_sel = 3'b100;
                reg_write = 1'b1;
                a_sel = 1'b1;
                b_sel = 1'b1;
                wb_sel = 2'b10;
                alu_sel = 4'b0000;
            end

            7'b1100111: begin // JALR
                imm_sel = 3'b000;
                reg_write = 1'b1;
                b_sel = 1'b1;
                wb_sel = 2'b10;
                alu_sel = 4'b0000;
            end

            7'b0110111: begin // LUI
                reg_write = 1'b1;
                imm_sel = 3'b011;
                b_sel = 1'b1;
                alu_sel = 4'b1010;
            end

            7'b0010111: begin // AUIPC
                reg_write = 1'b1;
                imm_sel = 3'b011;
                a_sel = 1'b1;
                b_sel = 1'b1;
                alu_sel = 4'b0000;
            end

            default: begin end
        endcase
        // Unsupported encodings have no architectural side effect.
        if (opcode == 7'b0110011 &&
            !(instruction[31:25] == 7'b0000000 ||
              (instruction[31:25] == 7'b0100000 && (funct3 == 0 || funct3 == 5))))
            reg_write = 0;
        if (opcode == 7'b0010011 &&
            ((funct3 == 1 && instruction[31:25] != 0) ||
             (funct3 == 5 && instruction[31:25] != 0 && instruction[31:25] != 7'b0100000)))
            reg_write = 0;
        if (opcode == 7'b0000011 &&
            !(funct3 == 0 || funct3 == 1 || funct3 == 2 || funct3 == 4 || funct3 == 5))
            reg_write = 0;
        if (opcode == 7'b0100011 && funct3 > 2) mem_write = 0;
        if (opcode == 7'b1100111 && funct3 != 0) reg_write = 0;
    end
endmodule