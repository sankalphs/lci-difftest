#include <stdio.h>

int main(int argc, char **argv) {
    volatile int *p = (int *)0;
    (void)argv;
    puts("before crash");
    fflush(stdout);
    if (argc < 5)
        *p = 1;
    return 0;
}
