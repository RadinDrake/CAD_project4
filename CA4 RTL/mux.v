module mux2to1 (
    input [15:0] a, b,
    input sel,
    output [15:0] out
);
    
    assign out = sel ? b : a;

endmodule

module mux4to1 #(parameter W = 8) (
    input  [W-1:0] a, b, c, d,
    input  [1:0]   sel,
    output [W-1:0] out
);

    assign out = (sel[0] == 0) ?
                    ((sel[1] == 0) ? d : c) :
                    ((sel[1] == 0) ? b : a);

endmodule