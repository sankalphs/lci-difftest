#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int main(int c, char **v) {
    char *p = malloc(8);
    memset(p, 0, 8);
    volatile int i = 8;
    int over = p[i];             /* one past the end */
    volatile int big = INT_MAX;
    int sum = big + c;           /* signed overflow */
    printf("DIFF::ran=%d\n", sum < 0 && over < 999);
    free(p);
    return 0;
}
