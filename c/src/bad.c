#include <stdio.h>
extern int missing(int);
int f(int x) {
    int unused = 1;
    if (x = 2)
        return missing(x);
    return x
        + 1;
}
int main(void) { return f(1); }
