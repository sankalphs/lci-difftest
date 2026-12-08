#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "calc.h"

int main(int argc, char **argv) {
    if (argc > 1 && strcmp(argv[1], "--version") == 0) {
        printf("calc %s\n", calc_version());
        return 0;
    }
    if (argc > 2 && strcmp(argv[1], "--exit") == 0) {
        return atoi(argv[2]);
    }
    printf("2+3=%d\n", calc_add(2, 3));
    return 0;
}
