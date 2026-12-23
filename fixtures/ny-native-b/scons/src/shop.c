#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include "prices.h"
int main(int argc, char **argv) {
  int n = 0, count = sizeof prices / sizeof *prices;
  for (int i = 1; i < argc; i++) { int k = atoi(argv[i]); assert(k < count); if (k < count - 1) n += prices[k]; }
  printf("%d\n", n);
  return 0;
}
