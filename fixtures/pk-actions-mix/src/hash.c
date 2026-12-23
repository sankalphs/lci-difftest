#include <stdint.h>
#include <stdio.h>
uint32_t fnv(const char *s) { uint32_t h = 2166136261u; for (; *s; s++) h = (h ^ (uint8_t)*s) * 16777619u; return h; }
#ifndef NO_MAIN
int main(int argc, char **argv) { for (int i = 1; i < argc; i++) printf("%08x\n", fnv(argv[i])); return argc < 2 ? 64 : 0; }
#endif
