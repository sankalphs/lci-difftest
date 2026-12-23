#include <stdio.h>
#include <stdlib.h>
#include "conv.h"
#include "version.h"
int main(int argc, char **argv) {
  char *end;
  if (argc < 2) return 2;
  long x = strtol(argv[1], &end, 10);
  if (*end) return 3;
  printf("%s", VERSION);
  for (int i = 0; i < conv_count(); i++) printf(" %d%s", conv(i, (int)x), conv_name(i));
  puts("");
  return 0;
}
