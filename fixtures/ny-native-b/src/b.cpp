#include <vector>
#include "a.h"
int total(const std::vector<int>& v) { int s = 0; for (int x : v) s += twice(x); return s; }
