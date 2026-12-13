module addersubtractor(
    input  [15:0] a,
    input  [15:0] b,
    input  sel_op,
    output [15:0] y
);

    assign y = sel_op ? (a - b) : (a + b);

endmodule