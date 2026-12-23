#include "check.h"
#include "ring.h"
int main(int argc, char **argv) {
    (void)argv;
    ring r;
    CHECK(ring_init(&r, 2) == 0);
    CHECK(ring_push(&r, 1000000000) == 0);
    /* UBSan: signed overflow only when an extra argument is given */
    ring_scale(&r, argc > 1 ? 4 : 2);
    CHECK(ring_sum(&r) != 0);
    ring_free(&r);
    return 0;
}
