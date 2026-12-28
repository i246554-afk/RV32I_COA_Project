module instruction_memory(
    input [31:0] address,
    output [31:0] instruction
);
    reg [31:0] memory [0:255];
    integer i;

    initial begin
        for (i = 0; i < 256; i = i + 1)
            memory[i] = 32'h00000013; // NOP: addi x0, x0, 0
        $readmemh("program.hex", memory);
    end

    assign instruction = memory[address[9:2]];
endmodule