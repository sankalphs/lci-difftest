`timescale 1ns/1ps
module t; reg clk = 0, rst = 1, push = 0, pop = 0; reg [7:0] d = 0; wire [7:0] q; wire full, empty; integer seed, i;
  fifo f(clk, rst, push, pop, d, q, full, empty); always #5 clk = ~clk;
  initial begin
    if (!$value$plusargs("seed=%d", seed)) seed = 1;
    $dumpfile("fifo.vcd"); $dumpvars(0, t); @(negedge clk) rst = 0;
    for (i = 0; i < 12; i = i + 1) @(negedge clk) begin d = $random(seed); push = $random(seed); pop = $random(seed); end
    $display("PASS fifo"); $finish;
  end
endmodule
