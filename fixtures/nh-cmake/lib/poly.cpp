#include "shapes.h"
int poly(int n) { int *p = new int[n]; for (int i = 0; i <= n; i++) p[i] = i; int r = p[n - 1]; delete[] p; return r; }
