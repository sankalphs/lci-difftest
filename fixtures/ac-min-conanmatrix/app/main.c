#include <stdio.h>
#include "low.h"
int main(void) { unsigned v = low(0xAB); printf("low nibble %u\n", v); return v == 11 ? 0 : 1; }
