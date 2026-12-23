#include "kv/kv.hpp"
#include "kv/version.hpp"
#include <cstdio>
int main() {
  kv::Store s;
  s.set("a", "1");
  s.set("b", "2");
  std::printf("version %s\n", KV_VERSION);
  if (s.get("a") != "1" || s.get("zz") || kv::upper("ab-c") != "AB-C")
    return 1;
  return s.keys().size() == 2 ? 0 : 2;
}
