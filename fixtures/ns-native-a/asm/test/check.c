#include <stdio.h>
int sumbytes(const unsigned char *p, long n);
long countch(const char *s, int c);
int table_sum(void);
static int bad;
static void eq(const char *what, long got, long want) {
    printf("%s %s: %ld\n", got == want ? "ok" : "FAIL", what, got);
    fflush(stdout);
    if (got != want) { bad++; printf("::error file=asm/src/lib.asm,title=%s::got %ld, want %ld\n", what, got, want); }
}
int main(void) {
    eq("sum", sumbytes((const unsigned char *)"\x01\x02\xff", 3), 258);
    eq("empty", sumbytes((const unsigned char *)"", 0), 0);
    eq("count", countch("banana", 'a'), 3);
    eq("table", table_sum(), 40);
    return bad;
}
