// ROM: 256 words (1 KiB), no aliasing beyond its address range.
module instruction_memory #(parameter PROGRAM_FILE = "programs/original.hex") (
    input [31:0] address,
    output [31:0] instruction
);
    reg [31:0] memory [0:255];
    integer i;
    initial begin
        for (i = 0; i < 256; i = i + 1) memory[i] = 32'h00000013;
        $readmemh(PROGRAM_FILE, memory);
    end
    assign instruction = (address < 1024 && address[1:0] == 0)
                         ? memory[address[9:2]] : 32'h00000013;
endmodule
