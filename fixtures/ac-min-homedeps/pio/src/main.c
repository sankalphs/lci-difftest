#include <stdio.h>
#include <aclow.h>
int main(void) { printf("low %d\n", aclow(0xAB)); return aclow(0xAB) == 11 ? 0 : 1; }
