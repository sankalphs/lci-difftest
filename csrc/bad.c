#include <stdio.h>

int main(void) {
    /* Planted compile error: undeclared identifier and missing semicolon. */
    printf("%d\n", undeclared_value)
    return 0;
}
