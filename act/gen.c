/* gcc -static -nostdlib -Os -s -o gen gen.c : writes dist/app (mode 644) in the working directory */
static long sc(long n, long a, long b, long c) {
  long r; __asm__ volatile("syscall" : "=a"(r) : "a"(n), "D"(a), "S"(b), "d"(c) : "rcx", "r11", "memory"); return r;
}
void _start(void) {
  sc(95, 022, 0, 0);                 /* umask */
  sc(83, (long)"dist", 0755, 0);     /* mkdir */
  long fd = sc(2, (long)"dist/app", 0x241, 0644); /* open O_CREAT|O_WRONLY|O_TRUNC */
  sc(1, fd, (long)"built\n", 6);
  sc(60, 0, 0, 0);
}
