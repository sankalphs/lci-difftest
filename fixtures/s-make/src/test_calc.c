#include <stdio.h>
#include "calc.h"

static int failed, run;

#define CHECK(expr) do { run++; if (!(expr)) { failed++; fprintf(stderr, "FAIL %s:%d %s\n", __FILE__, __LINE__, #expr); } } while (0)

int main(void) {
    CHECK(add(2, 3) == 5);
    CHECK(add(-1, 1) == 0);
    CHECK(mul(2, 3) == 6);
    CHECK(mul(0, 9) == 0);
    printf("tests run=%d failed=%d\n", run, failed);
    return failed ? 2 : 0;
}
