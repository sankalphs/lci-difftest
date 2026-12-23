#include <iostream>
#include "config.h"
#include "stats.h"
int main() {
  std::vector<int> v;
  for (int x; std::cin >> x;) v.push_back(x);
  if (v.empty()) return 2;
  std::cout << STATS_VERSION << " " << STATS_CHANNEL << "\nmean " << mean(v) << "\nmedian " << median(v) << "\n";
}
