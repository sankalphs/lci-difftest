#include <demo.h>
#include <config.h>
#include <stdio.h>
int main(void) { printf("%d\n", demo()); return demo() != DEMO_VERSION; }
