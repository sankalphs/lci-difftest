#include "check.h"
#include "ring.h"
int main(void) {
    ring r; int v;
    CHECK(ring_init(&r, 3) == 0);
    CHECK(ring_push(&r, 1) == 0 && ring_push(&r, 2) == 0);
    CHECK(ring_sum(&r) == 3);
    CHECK(ring_pop(&r, &v) == 0 && v == 1);
    ring_free(&r);
    return 0;
}
