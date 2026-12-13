module top(
    input clk,
    input rst,
    input sample_en,
    input [7:0] x_in,
    output [7:0] y_out,
    output y_valid
);

    wire ld_s, ld_y, ld_x, ld_acc, clr_acc, sel_op, sel_add;
    wire [1:0] sel_mul, sel_coef;

    controller ctrl (
        .clk(clk), .rst(rst), .sample_en(sample_en),
        .ld_s(ld_s), .ld_y(ld_y), .ld_x(ld_x), .ld_acc(ld_acc), .clr_acc(clr_acc),
        .sel_mul(sel_mul), .sel_op(sel_op), .sel_coef(sel_coef), .sel_add(sel_add),
        .y_valid(y_valid)
    );

    dp datapath (
        .clk(clk), .rst(rst), .x(x_in),
        .ld_s(ld_s), .ld_y(ld_y), .ld_x(ld_x), .ld_acc(ld_acc), .clr_acc(clr_acc),
        .sel_mul(sel_mul), .sel_op(sel_op), .sel_coef(sel_coef), .sel_add(sel_add),
        .yout(y_out)
    );

endmodule