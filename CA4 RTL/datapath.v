module dp(
    input clk,
    input rst,
    input [7:0] x,
    input ld_s,
    input ld_y,
    input ld_x,
    input ld_acc,
    input clr_acc,
    input [1:0] sel_mul,
    input sel_op,
    input [1:0] sel_coef,
    input sel_add,
    output [7:0] yout
);

wire [7:0] sn, sn2, snmiddle;
wire [7:0] index;
wire [7:0] clampedout;
wire [1:0] yselect;

assign index = x + 8'b10000000;

ROM #(.W(8), .DEPTH(256), .AW(8), .FILE("sat_lut.mem"), .SYNC(1)) sat_LUT (.clk(clk), .en(ld_x), .addr(index), .data(sn));

register #(.W(8)) s1reg (.clk(clk), .rst(rst), .ld(ld_s), .clr(1'b0), .d(sn), .q(snmiddle));
register #(.W(8)) s2reg (.clk(clk), .rst(rst), .ld(ld_s), .clr(1'b0), .d(snmiddle), .q(sn2));

wire [8:0] dn;
subtractor sub (.a(sn), .b(sn2), .d(dn));

wire [7:0] y1, y2;
register #(.W(8)) y1reg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(clampedout), .q(y1));
register #(.W(8)) y2reg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(y1), .q(y2));

wire [8:0] multmuxout, signextendy1, signextendy2;

assign signextendy1 = {y1[7], y1};
assign signextendy2 = {y2[7], y2};
mux4to1 #(.W(9)) multmux (.a(9'b0), .b(signextendy1), .c(signextendy2), .d(dn), .sel(sel_mul), .out(multmuxout));

wire [7:0] coefficient;
ROM #(.W(8), .DEPTH(4), .AW(2), .FILE("coef.mem"), .SYNC(0)) coef (.clk(clk), .en(1'b0), .addr(sel_coef), .data(coefficient));

wire [15:0] multout;
multiplier mult (.coef(coefficient), .in(multmuxout), .out(multout));

wire [15:0] addin;
mux2to1 addmux(.a(multout), .b(16'd32), .sel(sel_add), .out(addin));


wire [15:0] accin, accout;
addersubtractor addsub(.a(accout), .b(addin), .sel_op(sel_op), .y(accin));

register #(.W(16)) accum (.clk(clk), .rst(rst), .ld(ld_acc), .clr(clr_acc), .d(accin), .q(accout));

wire [9:0] tn;

assign tn = accout[15:6];
clamp clmp(.t(tn), .out(yselect));

mux4to1 #(.W(8)) ymux (.a(8'b0), .b(8'b01111111), .c(8'b10000000), .d(tn[7:0]), .sel(yselect), .out(clampedout));

register #(.W(8)) youtreg (.clk(clk), .rst(rst), .ld(ld_y), .clr(1'b0), .d(clampedout), .q(yout));

endmodule