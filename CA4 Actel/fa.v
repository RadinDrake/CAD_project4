`timescale 1ps / 1ps

// ---------------------------------------------------------------------------
// Carry-save compressor cells (Actel c2 modules only).
// ---------------------------------------------------------------------------

// Full adder.  Input c must be the LATEST arriving one:
//   s  : 2 levels from a,b  /  1 level from c
//   cy : 1 level from any input
module fa (
    input  a,
    input  b,
    input  c,
    output s,
    output cy
);
    wire p;
    fn2 #(.TT(4'b0110)) x1 (.a(a), .b(b), .y(p));
    fn2 #(.TT(4'b0110)) x2 (.a(p), .b(c), .y(s));
    // cy = maj(a,b,c) : select (a,b), data (0,c,c,1)
    c2 mj (
        .D00(1'b0), .D01(c), .D10(c), .D11(1'b1),
        .A1(a), .B1(1'b0), .A0(b), .B0(1'b1),
        .out(cy)
    );
endmodule

// Full adder whose third input is the constant 1:  a + b + 1
//   s = ~(a ^ b),  cy = a | b   -> both in a single level
module fa_one (
    input  a,
    input  b,
    output s,
    output cy
);
    fn2 #(.TT(4'b1001)) x (.a(a), .b(b), .y(s));
    fn2 #(.TT(4'b1110)) o (.a(a), .b(b), .y(cy));
endmodule

// Full adder without carry output (most significant column, carry is dropped)
module fa_sum (
    input  a,
    input  b,
    input  c,
    output s
);
    wire p;
    fn2 #(.TT(4'b0110)) x1 (.a(a), .b(b), .y(p));
    fn2 #(.TT(4'b0110)) x2 (.a(p), .b(c), .y(s));
endmodule
