#include "calc.h"

int calc_add(int a, int b) { return a + b; }

int calc_mul(int a, int b) {
    int unused; /* planted warning: unused variable */
    return a + b; /* planted bug */
}

const char *calc_version(void) { return "1.1.0"; /* planted wrong version */ }
