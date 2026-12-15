`timescale 1ps / 1ps

// ---------------------------------------------------------------------------
// Basic cells built ONLY from Actel logic modules (c1 / c2).
// Every cell below costs exactly one Actel module (40 ps).
// ---------------------------------------------------------------------------

// Any 2-input boolean function in a single c2 module:  y = TT[{a,b}]
//   c2 selects D(s1,s0) with s1 = A1|B1 = a  and  s0 = A0&B0 = b.
module fn2 #(parameter [3:0] TT = 4'b1000) (
    input  a,
    input  b,
    output y
);
    c2 u (
        .D00(TT[0]), .D01(TT[1]), .D10(TT[2]), .D11(TT[3]),
        .A1(a), .B1(1'b0), .A0(b), .B0(1'b1),
        .out(y)
    );
endmodule

// y = ~a
module inv (
    input  a,
    output y
);
    fn2 #(.TT(4'b0011)) u (.a(a), .b(1'b0), .y(y));
endmodule

// y = a & b
module and2 (
    input  a,
    input  b,
    output y
);
    fn2 #(.TT(4'b1000)) u (.a(a), .b(b), .y(y));
endmodule

// y = a | b
module or2 (
    input  a,
    input  b,
    output y
);
    fn2 #(.TT(4'b1110)) u (.a(a), .b(b), .y(y));
endmodule

// y = a & ~b
module andn2 (
    input  a,
    input  b,
    output y
);
    fn2 #(.TT(4'b0100)) u (.a(a), .b(b), .y(y));
endmodule

// y = sel ? d1 : d0   (one c1 module)
module mux2 (
    input  sel,
    input  d0,
    input  d1,
    output y
);
    c1 u (
        .A0(d0), .A1(d1), .SA(sel),
        .B0(1'b0), .B1(1'b0), .SB(1'b0),
        .S0(1'b0), .S1(1'b0),
        .f(y)
    );
endmodule

// y = |a  : OR-reduction, 2-input tree of c2 modules (ceil(log2 W) levels)
module or_reduce #(parameter W = 8) (
    input  [W-1:0] a,
    output         y
);
    generate
        if (W == 1) begin : g_one
            assign y = a[0];
        end else begin : g_tree
            localparam WL = W / 2;
            localparam WH = W - WL;
            wire yl, yh;
            or_reduce #(.W(WL)) lo (.a(a[WL-1:0]),  .y(yl));
            or_reduce #(.W(WH)) hi (.a(a[W-1:WL]),  .y(yh));
            or2 u (.a(yl), .b(yh), .y(y));
        end
    endgenerate
endmodule
