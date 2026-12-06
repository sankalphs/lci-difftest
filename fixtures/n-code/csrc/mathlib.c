#include "mathlib.h"

int square(int x) { return x * x; }

/* Planted bug: cube is x*x*2. */
int cube(int x) { return x * x * 2; }
