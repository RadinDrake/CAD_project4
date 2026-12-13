module multiplier (
    input  [7:0]  coef,
    input  [8:0]  in,
    output [15:0] out
);

    wire [15:0] signextendcoef, signextendin;
    assign signextendcoef = {{8{coef[7]}}, coef};
    assign signextendin   = {{7{in[8]}},   in};

    assign out = signextendcoef * signextendin;

endmodule