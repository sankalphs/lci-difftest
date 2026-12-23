#include "stats.h"
#include <algorithm>
#include <cstddef>
#include <numeric>
double mean(const std::vector<int>& v) {
  return v.empty() ? 0 : std::accumulate(v.begin(), v.end(), 0.0) / static_cast<double>(v.size());
}
int median(std::vector<int> v) {
  std::sort(v.begin(), v.end());
  return v[v.size() / 2 + v.size() % 2];
}
