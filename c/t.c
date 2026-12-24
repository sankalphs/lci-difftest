#include <assert.h>
int total(int, int);
int main(void) {
  assert(total(100, 1) == 100);
  assert(total(100, 10) == 900);
  return 0;
}
