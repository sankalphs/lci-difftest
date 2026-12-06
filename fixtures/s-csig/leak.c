#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    char *p = malloc(64);
    p[0] = (char)argc;
    printf("%d\n", p[0]);
    p = NULL;
    if (argc > 1) {
        int big = 2147483647;
        big += argc; /* signed overflow for ubsan */
        printf("%d\n", big);
    }
    return 0;
}
