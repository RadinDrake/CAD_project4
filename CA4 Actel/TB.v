`timescale 1ps/1ps

module tb_top;

  reg        clk = 0, rst = 1, sample_en = 0;
  reg  [7:0] x_in = 0;
  wire [7:0] y_out;
  wire       y_valid;

  integer fin, fout;
  reg [7:0] v;

  top dut (.clk(clk), .rst(rst), .sample_en(sample_en),
           .x_in(x_in), .y_out(y_out), .y_valid(y_valid));

  initial begin
    clk = 0;
    forever #125 clk = ~clk;
  end

  always @(posedge clk)
    if (y_valid && !rst)
      $fwrite(fout, "%02x\n", y_out);

  initial begin
    fin  = $fopen("input.mem",  "r");
    fout = $fopen("output.mem", "w");

    #1000 rst = 0;

    // one sample every 8 cycles (2000 ps)
    while ($fscanf(fin, "%h", v) == 1) begin
      x_in      = v;
      sample_en = 1;
      #250  sample_en = 0;
      #1750;
    end

    #2500;
    $fclose(fin);
    $fclose(fout);
    $finish;
  end

endmodule