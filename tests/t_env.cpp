#include <cstdio>
#include <cstdlib>
int main() {
  const char *m = std::getenv("KV_MODE");
  std::printf("mode=%s\n", m ? m : "none");
  return 3; // PASS_REGULAR_EXPRESSION decides, not the exit code
}
