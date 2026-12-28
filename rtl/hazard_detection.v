// A load in EX produces data only at the end of MEM. Hold PC and IF/ID
// for one cycle and insert a bubble in ID/EX when ID actually uses its rd.
module hazard_detection(
    input id_valid, id_use_rs1, id_use_rs2,
    input [4:0] id_rs1, id_rs2,
    input ex_valid, ex_is_load,
    input [4:0] ex_rd,
    output stall
);
    assign stall = id_valid && ex_valid && ex_is_load && ex_rd != 0 &&
                   ((id_use_rs1 && id_rs1 == ex_rd) ||
                    (id_use_rs2 && id_rs2 == ex_rd));
endmodule
