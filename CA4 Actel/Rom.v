// General ROM, contents loaded from a hex file with $readmemh.
//   SYNC = 0 : combinational read  (data = mem[addr] in the same cycle)  -> coefficient ROM
//   SYNC = 1 : registered read, loads data on the clock edge when en = 1 -> saturator LUT
//
//   Saturator LUT : rom #(.W(8), .DEPTH(256), .AW(8), .FILE("sat_lut.mem"), .SYNC(1))
//   Coef ROM      : rom #(.W(8), .DEPTH(4),   .AW(2), .FILE("coef.mem"),    .SYNC(0))
module ROM #(
    parameter W     = 8,
    parameter DEPTH = 256,
    parameter AW    = 8,
    parameter FILE  = "rom.mem",
    parameter SYNC  = 0
) (
    input               clk,     // unused when SYNC = 0
    input               en,      // unused when SYNC = 0
    input  [AW-1:0]     addr,
    output [W-1:0]      data
);
    reg [W-1:0] mem [0:DEPTH-1];
    initial $readmemh(FILE, mem);

    generate
        if (SYNC) begin : g_sync
            reg [W-1:0] q;
            
            always @(posedge clk)
                if (en) q <= mem[addr];
            assign data = q;
            
        end 
        else begin : g_async
            assign data = mem[addr];
        end
    endgenerate
endmodule