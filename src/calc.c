#include "calc.h"

int add(int a, int b) { return a + b; }

/* planted bug: off by one */
int mul(int a, int b) { return a * b + 1; }
