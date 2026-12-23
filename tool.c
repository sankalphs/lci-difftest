#include <stdio.h>
#include <stdlib.h>
/* TODO */
int main(int c, char **v) { int x = c > 1 ? atoi(v[1]) : 0; printf("%d\n", x * x); return 0; }
