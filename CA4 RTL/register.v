module register #(parameter W = 16) (
    input  clk,
    input  rst,
    input  ld,
    input  clr,
    input  [W-1:0] d,
    output reg [W-1:0] q
);
    always @(posedge clk or posedge rst)
        if (rst | clr)
            q <= {W{1'b0}};
        else if (ld)
            q <= d;
endmodule