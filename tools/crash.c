#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    const char *m = argc > 1 ? argv[1] : "";
    printf("partial line without newline"); /* buffered: lost on a crash when stdout is a pipe */
    if (!strcmp(m, "segv")) { volatile int *p = NULL; *p = 1; }
    if (!strcmp(m, "abrt")) abort();
    if (!strcmp(m, "fpe")) { volatile int z = 0; printf("%d", 1 / z); }
    if (!strcmp(m, "hang")) { fflush(stdout); signal(SIGTERM, SIG_IGN); pause(); }
    if (!strcmp(m, "tty")) { printf("\nDIFF::tty=%d%d%d\n", isatty(0), isatty(1), isatty(2)); return 0; }
    return 0;
}
