#include <stdio.h>
int main(void) {
#ifdef NDEBUG
  puts("DIFF::ndebug=1");
#else
  puts("DIFF::ndebug=0");
#endif
}
