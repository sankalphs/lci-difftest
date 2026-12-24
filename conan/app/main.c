#include <stdio.h>
#include "codec.h"
int main(void) { unsigned v = codec_low(0xAB); printf("low nibble %u\n", v); return v == 11 ? 0 : 1; }
