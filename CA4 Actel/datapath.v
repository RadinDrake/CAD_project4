`timescale 1ps / 1ps

// ---------------------------------------------------------------------------
// Data path of the vocal-FX biquad, Actel modules only (ROMs excepted).
//
//   s[n] = sat_lut[x[n]]
//   d[n] = s[n] - s[n-2]
//   T[n] = B0*d[n] - A1*y[n-1] - A2*y[n-2] + 32
//   y[n] = clip(T[n] >>> 6, -128, 127)
//
// Pipeline (cycle 0 = sample accepted):
//   1  d = sn - s2                       prefix_adder  (6 levels)
//   2-3  carry-save MAC tree             mac_tree      (<= 6 levels / stage)
//   4  s_row + c_row                     prefix_adder  (6 levels)
//   5  saturate, update y / s histories  clamp         (2 levels)
// The A1*y[n-1] / A2*y[n-2] part of the tree is evaluated during cycles
// -2..1 (i.e. right after y[n-1] was produced) and merged with B0*d.
// ---------------------------------------------------------------------------
module dp (
    input        clk,
    input        rst,
    input  [7:0] x,
    input        ld_x,
    input        ld_b0,
    input        ld_a1,
    input        ld_a2,
    input  [1:0] sel_coef,
    input        ld_y,
    output [7:0] yout
);
    // ---- saturation LUT: address = x + 128 (flip the sign bit) -------------
    wire [7:0] index, sn;
    assign index[6:0] = x[6:0];
    inv idx_msb (.a(x[7]), .y(index[7]));

    ROM #(.W(8), .DEPTH(256), .AW(8), .FILE("sat_lut.mem"), .SYNC(1))
        sat_LUT (.clk(clk), .en(ld_x), .addr(index), .data(sn));

    // ---- s history ---------------------------------------------------------
    wire [7:0] s1, s2;
    register #(.W(8)) s1reg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(sn), .q(s1));
    register #(.W(8)) s2reg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(s1), .q(s2));

    // ---- d = sn - s2 (9 bit) -------------------------------------------------
    wire [8:0] d_c, d;
    prefix_adder #(.W(9), .INV_B(1)) sub (
        .a({sn[7], sn}), .b({s2[7], s2}), .cin(1'b1), .sum(d_c)
    );
    register #(.W(9)) dreg (.clk(clk), .rst(1'b0), .ld(1'b1), .clr(1'b0), .d(d_c), .q(d));

    // ---- coefficients (single ROM, loaded one by one) -----------------------
    wire [7:0] coef, b0, a1, a2;
    ROM #(.W(8), .DEPTH(4), .AW(2), .FILE("coef.mem"), .SYNC(0))
        coef_ROM (.clk(clk), .en(1'b0), .addr(sel_coef), .data(coef));
    register #(.W(8)) b0reg (.clk(clk), .rst(rst), .ld(ld_b0), .clr(1'b0), .d(coef), .q(b0));
    register #(.W(8)) a1reg (.clk(clk), .rst(rst), .ld(ld_a1), .clr(1'b0), .d(coef), .q(a1));
    register #(.W(8)) a2reg (.clk(clk), .rst(rst), .ld(ld_a2), .clr(1'b0), .d(coef), .q(a2));

    // ---- carry-save MAC tree + carry-propagate adder -------------------------
    wire [7:0]  y1, y2;
    wire [15:0] s_row, c_row, t;
    mac_tree tree (
        .clk(clk), .y1(y1), .y2(y2), .a1(a1), .a2(a2), .b0(b0), .d(d),
        .s_row(s_row), .c_row(c_row)
    );
    prefix_adder #(.W(16), .SUM_LO(6)) cpa (
        .a(s_row), .b(c_row), .cin(1'b0), .sum(t)
    );

    wire [9:0] tn;
    register #(.W(10)) tnreg (.clk(clk), .rst(1'b0), .ld(1'b1), .clr(1'b0), .d(t[15:6]), .q(tn));

    // ---- saturation and output history ---------------------------------------
    wire [7:0] y_next;
    clamp sat (.tn(tn), .y(y_next));

    register #(.W(8)) y1reg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(y_next), .q(y1));
    register #(.W(8)) y2reg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(y1),     .q(y2));

    assign yout = y1;
endmodule
