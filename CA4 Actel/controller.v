`timescale 1ps / 1ps

// ---------------------------------------------------------------------------
// One-hot token controller (7 flip-flops, built from `register` + Actel cells).
//
// cycle 0 : sample_en high  -> start, saturation LUT latches x       (ld_x)
// cycle 1 : sn valid, d = sn - s[n-2] computed, B0 loaded            (tok[0])
// cycle 2 : A1 loaded                                                (tok[1])
// cycle 3 : A2 loaded                                                (tok[2])
// cycle 4 : (tree result valid, carry-propagate add)                 (tok[3])
// cycle 5 : saturate, y / s histories updated                        (tok[4] = ld_y)
// cycle 6 : y_valid                                                  (tok[5])
// cycle 7 : idle guard, the next sample may be accepted in cycle 8   (tok[6])
//
// A new sample is accepted only while no token is circulating (busy = 0).
// ---------------------------------------------------------------------------
module controller (
    input        clk,
    input        rst,
    input        sample_en,
    output       ld_x,
    output       ld_b0,
    output       ld_a1,
    output       ld_a2,
    output [1:0] sel_coef,
    output       ld_y,
    output       y_valid
);
    wire [6:0] tok;
    wire       busy;

    or_reduce #(.W(7)) u_busy (.a(tok), .y(busy));
    andn2 u_start (.a(sample_en), .b(busy), .y(ld_x));

    register #(.W(7)) tokens (
        .clk(clk), .rst(rst), .ld(1'b1), .clr(1'b0),
        .d({tok[5:0], ld_x}), .q(tok)
    );

    assign ld_b0    = tok[0];
    assign ld_a1    = tok[1];
    assign ld_a2    = tok[2];
    assign sel_coef = {tok[2], tok[1]};   // 0 -> B0, 1 -> A1, 2 -> A2
    assign ld_y     = tok[4];
    assign y_valid  = tok[5];
endmodule
