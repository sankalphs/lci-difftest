#include "Vfir.h"
#include "verilated.h"
#include "verilated_cov.h"
#include <cstdio>
#include <cstdlib>
int main(int argc, char **argv) {
    VerilatedContext ctx;
    ctx.commandArgs(argc, argv);
    Vfir top{&ctx};
    const int in[] = {1, 2, 3, 4, -1, 0, 0, 0}, want[] = {1, 4, 10, 14, 12, 4, -11, 2};
    long sum = 0; int bad = 0;
    auto tick = [&] { top.clk = 0; top.eval(); top.clk = 1; top.eval(); ctx.timeInc(1); };
    top.rst = 1; tick(); top.rst = 0;
    for (int i = 0; i < 8; i++) {
        top.x = in[i]; tick();
        int y = int(top.y << 12) >> 12; sum += y;
        if (y != want[i]) { std::printf("::error file=verilog/rtl/fir.sv,title=sample %d::got %d, want %d\n", i, y, want[i]); bad++; }
    }
    top.final();
    ctx.coveragep()->write("coverage.dat");
    if (const char *f = std::getenv("GITHUB_OUTPUT")) { FILE *o = std::fopen(f, "a"); std::fprintf(o, "sum=%ld\n", sum); std::fclose(o); }
    return bad ? 20 + bad : 0;
}
