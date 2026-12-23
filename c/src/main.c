#include <stdio.h>
#include <stdlib.h>
int main(int argc, char **argv) {
  int unused;
  if (argc < 2) { int *p = NULL; printf("DIFF::before=1\n"); fflush(stdout); *p = 1; }
  printf("DIFF::sq=%d\n", atoi(argv[1]) * atoi(argv[1]));
  return 0;
}
