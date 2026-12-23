#include "ring.h"
#include <stdlib.h>

int ring_init(ring *r, size_t cap) {
    r->buf = malloc(cap * sizeof *r->buf);
    r->cap = cap;
    r->head = r->len = 0;
    return r->buf ? 0 : -1;
}

void ring_free(ring *r) {
    free(r->buf);
    r->buf = NULL;
}

int ring_push(ring *r, int v) {
    if (r->len == r->cap)
        return -1;
#ifdef BUG_OVERFLOW
    r->buf[r->head + r->len] = v; /* no wrap: writes past the end */
#else
    r->buf[(r->head + r->len) % r->cap] = v;
#endif
    r->len++;
    return 0;
}

int ring_pop(ring *r, int *v) {
    if (!r->len)
        return -1;
    *v = r->buf[r->head];
    r->head = (r->head + 1) % r->cap;
    r->len--;
    return 0;
}

int ring_sum(const ring *r) {
    int s = 0;
    for (size_t i = 0; i < r->len; i++)
        s += r->buf[(r->head + i) % r->cap];
    return s;
}

int ring_scale(ring *r, int k) {
    for (size_t i = 0; i < r->len; i++)
        r->buf[(r->head + i) % r->cap] *= k;
    return 0;
}
