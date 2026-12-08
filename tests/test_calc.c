#include <stdio.h>
#include <string.h>
#include "calc.h"

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    if (strcmp(argv[1], "add") == 0) {
        int r = calc_add(2, 3);
        printf("add: %d\n", r);
        return r == 5 ? 0 : 1;
    }
    if (strcmp(argv[1], "mul") == 0) {
        int r = calc_mul(2, 3);
        printf("mul: %d (want 6)\n", r);
        return r == 6 ? 0 : 1;
    }
    return 2;
}
