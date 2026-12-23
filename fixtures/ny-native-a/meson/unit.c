#include <stdio.h>
#include "conv.h"
static int bad;
static void eq(int got, int want, const char *what) { if (got != want) { printf("::error file=meson/unit.c::%s: %d, not %d\n", what, got, want); bad = 1; } }
int main(void) { eq(conv(0, 100), 212, "100C"); eq(conv(0, 37), 99, "37C"); eq(conv(0, -40), -40, "-40C"); return bad; }
