#include "check.h"
#include "ring.h"
int main(void) {
    ring r; int v;
    CHECK(ring_init(&r, 4) == 0);
    for (int i = 0; i < 4; i++) CHECK(ring_push(&r, i) == 0);
    CHECK(ring_push(&r, 9) == -1);
    CHECK(ring_pop(&r, &v) == 0 && v == 0);
    CHECK(ring_push(&r, 9) == 0);
    CHECK(ring_sum(&r) == 1 + 2 + 3 + 9);
    ring_free(&r);
    return 0;
}
