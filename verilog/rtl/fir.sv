// 4 tap FIR filter, coefficients from a hex file
module fir #(parameter int TAPS = 4) (
    input logic clk,
    input logic rst,
    input logic signed [7:0] x,
    output logic signed [19:0] y
);
    logic signed [7:0] coef [TAPS];
    logic signed [7:0] line [TAPS];
    logic [3:0] dbg;
    initial $readmemh("rtl/coef.hex", coef);

    always_ff @(posedge clk) begin
        if (rst) for (int i = 0; i < TAPS; i++) line[i] <= '0;
        else begin
            line[0] <= x;
            for (int i = 1; i < TAPS; i++) line[i] <= line[i-1];
        end
        dbg <= dbg + 4'd1;
    end

    always_comb begin
        y = '0;
        for (int i = 0; i < TAPS; i++) y += 20'(coef[i] * line[i]);
    end
endmodule
