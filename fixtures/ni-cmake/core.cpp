int plus_(int a, int b) { return a + b; }
#ifdef NDEBUG
int mode() { return 0; }
#else
int mode() { return 1; }
#endif
