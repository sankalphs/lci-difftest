#include "low.h"
unsigned low(unsigned v) {
    unsigned mask(void) { return 0xF; }   /* planted: a function in a function, only gcc takes it */
    return v & mask();
}
