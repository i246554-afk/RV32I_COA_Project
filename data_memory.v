module data_memory(
    input clk,
    input mem_write,
    input [2:0] funct3,
    input [31:0] address,
    input [31:0] write_data,
    output reg [31:0] read_data
);
    reg [7:0] memory [0:4095];
    integer i;
    reg [7:0] byte_value;
    reg [15:0] half_value;

    initial begin
        for (i = 0; i < 4096; i = i + 1)
            memory[i] = 8'b0;
    end

    always @(*) begin
        byte_value = memory[address[11:0]];
        half_value = {memory[(address[11:0] + 12'd1)], memory[address[11:0]]};
        case (funct3)
            3'b000: read_data = {{24{byte_value[7]}}, byte_value};
            3'b001: read_data = {{16{half_value[15]}}, half_value};
            3'b010: read_data = {memory[(address[11:0] + 12'd3)], memory[(address[11:0] + 12'd2)], memory[(address[11:0] + 12'd1)], memory[address[11:0]]};
            3'b100: read_data = {24'b0, byte_value};
            3'b101: read_data = {16'b0, half_value};
            default: read_data = 32'b0;
        endcase
    end

    always @(posedge clk) begin
        if (mem_write) begin
            case (funct3)
                3'b000: memory[address[11:0]] <= write_data[7:0];
                3'b001: begin
                    memory[address[11:0]] <= write_data[7:0];
                    memory[address[11:0] + 12'd1] <= write_data[15:8];
                end
                3'b010: begin
                    memory[address[11:0]] <= write_data[7:0];
                    memory[address[11:0] + 12'd1] <= write_data[15:8];
                    memory[address[11:0] + 12'd2] <= write_data[23:16];
                    memory[address[11:0] + 12'd3] <= write_data[31:24];
                end
                default: begin end
            endcase
        end
    end
endmodule