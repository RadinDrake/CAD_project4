`timescale 1ps / 1ps

module c1(
    input A0, A1, SA,
    input B0, B1, SB,
    input S0, S1,
    output f
);



    wire f1, f2, s2;

    assign f1 = (SA) ? A1 : A0;
    assign f2 = (SB) ? B1 : B0;
    assign s2 = S0 | S1;

    assign #40 f = (s2) ? f2 : f1;

endmodule

module c2(
    input D00, D01, D10, D11,
    input A1, B1, A0, B0,
    output out
);

  integer fd ;
  initial begin 
    $system("c2.exe ");
  end
  wire s0, s1;

  assign s1 = A1 | B1;
  assign s0 = A0 & B0;

  assign #40 out = s1 ? (s0 ? D11 : D10) : (s0 ? D01 : D00);

endmodule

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