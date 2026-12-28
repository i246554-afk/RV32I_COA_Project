// 4 KiB little-endian byte-addressable RAM. Asynchronous reads,
// synchronous writes. Only in-range, naturally aligned accesses supported.
// RAM starts at zero and persists across CPU reset; reset gates stores at top.
module data_memory(
    input clk, mem_write,
    input [2:0] funct3,
    input [31:0] address, write_data,
    output reg [31:0] read_data
);
    reg [7:0] memory [0:4095];
    integer i;
    initial for (i=0; i<4096; i=i+1) memory[i]=0;

    always @(*) begin
        read_data = 0;
        if (address < 4096) begin
            case (funct3)
                3'b000: read_data = {{24{memory[address][7]}}, memory[address]};
                3'b100: read_data = {24'b0, memory[address]};
                3'b001: if (!address[0])
                    read_data = {{16{memory[address+1][7]}}, memory[address+1], memory[address]};
                3'b101: if (!address[0])
                    read_data = {16'b0, memory[address+1], memory[address]};
                3'b010: if (address[1:0] == 0)
                    read_data = {memory[address+3], memory[address+2], memory[address+1], memory[address]};
                default: read_data = 0;
            endcase
        end
    end

    always @(posedge clk) begin
        if (mem_write && address < 4096) begin
            case (funct3)
                3'b000: memory[address] <= write_data[7:0];
                3'b001: if (!address[0]) begin
                    memory[address] <= write_data[7:0];
                    memory[address+1] <= write_data[15:8];
                end
                3'b010: if (address[1:0] == 0) begin
                    memory[address] <= write_data[7:0];
                    memory[address+1] <= write_data[15:8];
                    memory[address+2] <= write_data[23:16];
                    memory[address+3] <= write_data[31:24];
                end
                default: begin end
            endcase
        end
    end
endmodule
