module branch_comparator(
    input [31:0] a,
    input [31:0] b,
    input unsigned_compare,
    output equal,
    output less_than
);
    assign equal = (a == b);
    assign less_than = unsigned_compare ? (a < b) : ($signed(a) < $signed(b));
endmodule