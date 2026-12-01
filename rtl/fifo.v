module fifo #(parameter N = 4) (input clk, rst, push, pop, input [7:0] d, output reg [7:0] q, output full, empty);
  reg [7:0] mem [0:N-1]; reg [2:0] cnt; reg [1:0] w, r;
  assign full = cnt == N, empty = cnt == 0;
  always @(posedge clk)
    if (rst) begin cnt <= 0; w <= 0; r <= 0; end
    else begin
      if (push && !full) begin mem[w] <= d; w <= w + 1; end
      if (pop && !empty) begin q <= mem[r]; r <= r + 1; end
      cnt <= cnt + (push && !full) - (pop && !empty);
    end
endmodule
