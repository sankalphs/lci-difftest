#include "kv/kv.hpp"
#include <cstdio>
// Planted: depends on the sorted order of std::map; the hash backend fails.
int main() {
  kv::Store s;
  for (const char *k : {"pear", "apple", "fig", "date", "kiwi", "lime", "plum"})
    s.set(k, "x");
  auto k = s.keys();
  for (size_t i = 1; i < k.size(); i++)
    if (k[i - 1] > k[i]) {
      std::fprintf(stderr, "order: %s before %s\n", k[i - 1].c_str(), k[i].c_str());
      return 1;
    }
  return 0;
}
