#include <string>
// Planted for clang-tidy: use after move.
std::string twice(std::string s) {
  std::string a = std::move(s);
  return a + s;
}
