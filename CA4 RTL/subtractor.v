module subtractor (
    input  [7:0] a, b,
    output [8:0] d
);
    wire [8:0] signextenda, signextendb;
    assign signextenda = {a[7], a};
    assign signextendb = {b[7], b};
    assign d = signextenda - signextendb;
endmodule