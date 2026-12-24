#include <stdio.h>
int demo(void);
int main(void) { printf("%d\n", demo()); return demo() != 42; }
