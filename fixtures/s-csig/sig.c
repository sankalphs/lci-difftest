#include <assert.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static int depth(int n) {
    volatile char buf[1024];
    buf[0] = (char)n;
    return depth(n + 1) + buf[0];
}

int main(int argc, char **argv) {
    const char *m = argc > 1 ? argv[1] : "ok";
    volatile int zero = 0;
    if (!strcmp(m, "abort")) abort();
    if (!strcmp(m, "assert")) assert(zero == 1);
    if (!strcmp(m, "fpe")) return 10 / zero;
    if (!strcmp(m, "stack")) return depth(0);
    if (!strcmp(m, "term")) raise(SIGTERM);
    if (!strcmp(m, "kill")) raise(SIGKILL);
    if (!strcmp(m, "pipe")) raise(SIGPIPE);
    if (!strcmp(m, "exit255")) exit(255);
    if (!strcmp(m, "exit256")) exit(256);
    if (!strcmp(m, "sigpipe-disp")) {
        struct sigaction sa;
        sigaction(SIGPIPE, NULL, &sa);
        printf("%s\n", sa.sa_handler == SIG_IGN ? "ignored" : sa.sa_handler == SIG_DFL ? "default" : "handler");
        return 0;
    }
    if (!strcmp(m, "blocked")) {
        sigset_t s;
        sigprocmask(SIG_BLOCK, NULL, &s);
        int n = 0;
        for (int i = 1; i < 32; i++) n += sigismember(&s, i);
        printf("%d\n", n);
        return 0;
    }
    if (!strcmp(m, "pgrp")) {
        printf("%s\n", getpgrp() == getpid() ? "leader" : "member");
        return 0;
    }
    puts("ok");
    return 0;
}
