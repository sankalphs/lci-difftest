#include <stdio.h>
#include <bits.h>
int main(void) { unsigned v = bits_low(0xAB); printf("low nibble %u\n", v); return v == 11 ? 0 : 1; }
