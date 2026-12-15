`timescale 1ps / 1ps

module top (
    input        clk,
    input        rst,
    input        sample_en,
    input  [7:0] x_in,
    output [7:0] y_out,
    output       y_valid
);
    wire       ld_x, ld_b0, ld_a1, ld_a2, ld_y;
    wire [1:0] sel_coef;

    controller ctrl (
        .clk(clk), .rst(rst), .sample_en(sample_en),
        .ld_x(ld_x), .ld_b0(ld_b0), .ld_a1(ld_a1), .ld_a2(ld_a2),
        .sel_coef(sel_coef), .ld_y(ld_y), .y_valid(y_valid)
    );

    dp datapath (
        .clk(clk), .rst(rst), .x(x_in),
        .ld_x(ld_x), .ld_b0(ld_b0), .ld_a1(ld_a1), .ld_a2(ld_a2),
        .sel_coef(sel_coef), .ld_y(ld_y), .yout(y_out)
    );
endmodule
