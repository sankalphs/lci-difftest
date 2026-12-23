#include <cassert>
#include <cstring>
#include <cstdio>
int plus_(int, int);
int main(int c, char **v) {
  if (!std::strcmp(v[1], "plus")) return plus_(1, 2) == 3 ? 0 : 1;
  assert(plus_(1, 2) == 4 && "bad plus");
  std::puts("no assert");
}
