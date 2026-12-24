#include "codec.h"
#include "bits.h"
unsigned codec_low(unsigned v) { struct bits b = {.value = v, .width = 4}; return bits_mask(b); }
