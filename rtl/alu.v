module alu (input [1:0] op, input [7:0] a, b, output reg [7:0] y, output reg c);
  // BUG: no default, and the carry of the subtraction is wrong
  always @*
    case (op)
      2'd0: {c, y} = a + b;
      2'd1: {c, y} = {1'b0, a - b};
      2'd2: begin y = a & b; c = 0; end
    endcase
endmodule
module top(input [3:0] x, output [7:0] z); alu u(.op(2'd0), .a(x), .b(8'd1), .y(z)); endmodule
