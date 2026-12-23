#include "greet.h"
#include <stdio.h>
#include <string.h>
int main(int argc, char **argv) {
  if (argc > 1 && !strcmp(argv[1], "--version")) { puts(VERSION); return 0; }
  puts(greet(argc));
  return 0;
}
