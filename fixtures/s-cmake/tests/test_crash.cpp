#include <cstdio>

int main(int argc, char **) {
    volatile int *p = nullptr;
    std::puts("crash test starts");
    std::fflush(stdout);
    if (argc < 5)
        *p = 7;
    return 0;
}
