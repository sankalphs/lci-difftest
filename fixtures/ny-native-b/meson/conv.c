#include "conv.h"
#include <rounding.h>
struct unit { const char *name; int a, b, c; };
static const struct unit units[] = {
#include "table.h"
};
int conv_count(void) { return (int)(sizeof units / sizeof *units); }
const char *conv_name(int i) { return units[i].name; }
int conv(int i, int x) { return rounded_div(x * units[i].a, units[i].b) + units[i].c; }
