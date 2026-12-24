#include "bits.h"
unsigned bits_mask(struct bits b) { return b.value & ((1u << b.length) - 1); }
