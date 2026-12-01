module t; reg [1:0] op; reg [7:0] a, b; wire [7:0] y; wire c; integer seed, i, bad = 0;
  alu u(op, a, b, y, c);
  initial begin
    if (!$value$plusargs("seed=%d", seed)) seed = 1;
    $display("seed %0d", seed);
    for (i = 0; i < 50; i = i + 1) begin a = $random(seed); b = $random(seed); op = 1; #1 if (c !== (a < b)) bad = bad + 1; end
    if (bad) begin $display("FAIL alu borrow"); if ($test$plusargs("strict")) $fatal(1, "strict"); else $finish; end
    else $display("PASS alu");
  end
endmodule
