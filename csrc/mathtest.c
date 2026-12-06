#include <assert.h>
#include <stdio.h>
#include "mathlib.h"

int main(void) {
    printf("DIFF::c_square=%d\n", square(3));
    fflush(stdout);
    assert(cube(3) == 27);
    printf("DIFF::c_never=1\n");
    return 0;
}
