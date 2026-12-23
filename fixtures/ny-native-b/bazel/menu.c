#include <stdio.h>
#include "channel.h"
#define DISH(name, price) {name, price},
static const struct { const char *name; int price; } dishes[] = {
#include "dishes.h"
};
int main(void) {
  int sum = 0;
  for (unsigned i = 1; i < sizeof dishes / sizeof *dishes; i++) sum += dishes[i].price;
  printf("%s %d\n", CHANNEL, sum);
  return 0;
}
