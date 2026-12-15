`timescale 1ps / 1ps

// ---------------------------------------------------------------------------
// Kogge-Stone parallel-prefix adder built from Actel modules.
//
//   sum = a + (INV_B ? ~b : b) + cin           (modulo 2^W)
//
//   Depth (Actel modules) = 1 (pg) + ceil(log2 W) (prefix) + 1 (sum xor)
//     W = 16 -> 6 levels = 240 ps
//     W =  9 -> 6 levels = 240 ps
//
//   * generate/propagate cells are single c2 modules (any 2-input function),
//     the optional inversion of b is folded into their truth table.
//   * cin is folded into the generate cell of bit 0 (majority function).
//   * the prefix operator  G = Gi | (Pi & Gj)  is ONE c2 module.
//   * sum bits below SUM_LO are not generated (only their carries are used).
// ---------------------------------------------------------------------------
module prefix_adder #(
    parameter W      = 16,
    parameter INV_B  = 0,
    parameter SUM_LO = 0
) (
    input  [W-1:0] a,
    input  [W-1:0] b,
    input          cin,
    output [W-1:0] sum
);
    function integer clog2;
        input integer v;
        integer k;
        begin
            clog2 = 0;
            for (k = 1; k < v; k = k * 2) clog2 = clog2 + 1;
        end
    endfunction

    localparam L = clog2(W);

    wire [W-1:0]       p0;                 // bit propagate (a ^ b')
    wire [(L+1)*W-1:0] G, P;               // prefix levels, level l at [l*W +: W]

    genvar i, l;
    generate
        for (i = 0; i < W; i = i + 1) begin : g_pg
            fn2 #(.TT(INV_B ? 4'b1001 : 4'b0110)) px (.a(a[i]), .b(b[i]), .y(p0[i]));
            if (i == 0) begin : g_lsb
                // G0 = maj(a0, b0', cin)
                if (INV_B) begin : g_inv
                    c2 gx (.D00(cin), .D01(1'b0), .D10(1'b1), .D11(cin),
                           .A1(a[0]), .B1(1'b0), .A0(b[0]), .B0(1'b1), .out(G[0]));
                end else begin : g_pos
                    c2 gx (.D00(1'b0), .D01(cin), .D10(cin), .D11(1'b1),
                           .A1(a[0]), .B1(1'b0), .A0(b[0]), .B0(1'b1), .out(G[0]));
                end
            end else begin : g_hi
                fn2 #(.TT(INV_B ? 4'b0100 : 4'b1000)) gx (.a(a[i]), .b(b[i]), .y(G[i]));
            end
            assign P[i] = p0[i];
        end

        for (l = 0; l < L; l = l + 1) begin : g_lvl
            for (i = 0; i < W; i = i + 1) begin : g_bit
                if (i >= (1 << l)) begin : g_comb
                    // G' = G[i] | (P[i] & G[i-span])
                    c2 gc (.D00(1'b0), .D01(1'b1), .D10(1'b1), .D11(1'b1),
                           .A1(G[l*W + i]), .B1(1'b0),
                           .A0(P[l*W + i]), .B0(G[l*W + i - (1 << l)]),
                           .out(G[(l+1)*W + i]));
                    if (i >= (2 << l)) begin : g_p
                        and2 pc (.a(P[l*W + i]), .b(P[l*W + i - (1 << l)]),
                                 .y(P[(l+1)*W + i]));
                    end
                end else begin : g_pass
                    assign G[(l+1)*W + i] = G[l*W + i];
                    assign P[(l+1)*W + i] = P[l*W + i];
                end
            end
        end

        // sum[i] = p0[i] ^ carry_into_i
        for (i = SUM_LO; i < W; i = i + 1) begin : g_sum
            if (i == 0) begin : g_s0
                fn2 #(.TT(4'b0110)) sx (.a(p0[0]), .b(cin), .y(sum[0]));
            end else begin : g_si
                fn2 #(.TT(4'b0110)) sx (.a(p0[i]), .b(G[L*W + i - 1]), .y(sum[i]));
            end
        end
        for (i = 0; i < SUM_LO; i = i + 1) begin : g_nosum
            assign sum[i] = 1'b0;
        end
    endgenerate
endmodule
