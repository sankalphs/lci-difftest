#include "sum.h"
int c_sum(const int *v, int n) { int s = START; for (int i = 0; i < n; i++) s += v[i]; return s; }
