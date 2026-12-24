#include <stdio.h>
#include <pthread.h>
#include <string.h>
int g; void *w(void *a) { for (int i = 0; i < 1000; i++) g++; return a; }
int main(int c, char **v) { char b[4]; if (c > 1 && !strcmp(v[1], "race")) { pthread_t a, d; pthread_create(&a, 0, w, 0); pthread_create(&d, 0, w, 0); pthread_join(a, 0); pthread_join(d, 0); }
  if (c > 1 && !strcmp(v[1], "ovf")) { int x = 0x7fffffff; x += c; printf("%d\n", x); } if (c > 1 && !strcmp(v[1], "stack")) { volatile int i = 4 + c; b[i] = 1; } return 0; }
