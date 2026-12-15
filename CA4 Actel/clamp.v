`timescale 1ps / 1ps

// ---------------------------------------------------------------------------
// Rounding is done in the accumulator (+32); this module performs the final
// saturation of  tn = T >>> 6  (10-bit signed) to the 8-bit range [-128,127].
//
//   q    = tn9 ? (tn8 & tn7) : (tn8 | tn7)       1 c1 module
//          (tn9=0: q=1 <=> positive overflow,  tn9=1: q=0 <=> negative overflow)
//   y[k] = tn9 ? (q & tn[k]) : (q | tn[k])       1 c1 module   (k = 0..6)
//   y[7] = tn9                                   (sign never changes)
//
// Depth: 2 Actel levels = 80 ps.
// ---------------------------------------------------------------------------
module clamp (
    input  [9:0] tn,
    output [7:0] y
);
    wire q;

    c1 ovf (
        .S0(tn[9]), .S1(1'b0),
        .SA(tn[8]), .A1(1'b1),   .A0(tn[7]),
        .SB(tn[8]), .B1(tn[7]),  .B0(1'b0),
        .f(q)
    );

    genvar k;
    generate
        for (k = 0; k < 7; k = k + 1) begin : g_bit
            c1 sel (
                .S0(tn[9]), .S1(1'b0),
                .SA(q), .A1(1'b1),   .A0(tn[k]),
                .SB(q), .B1(tn[k]),  .B0(1'b0),
                .f(y[k])
            );
        end
    endgenerate

    assign y[7] = tn[9];
endmodule
