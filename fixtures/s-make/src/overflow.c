#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    int *a = malloc(4 * sizeof(int));
    (void)argv;
    for (int i = 0; i <= 4 + (argc > 9); i++)
        a[i] = i;
    printf("%d\n", a[0]);
    free(a);
    return 0;
}
