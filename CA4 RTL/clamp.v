module clamp(
    input  [9:0] t,
    output [1:0] out
);

    wire [2:0] msb3;
    wire negovf, posovf;

    assign msb3   = t[9:7];
    assign posovf = ~msb3[2] & (|msb3[1:0]);
    assign negovf =  msb3[2] & ~(&msb3[1:0]);

    assign out = {negovf, posovf};

endmodule
