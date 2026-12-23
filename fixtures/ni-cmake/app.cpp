#include <cstdlib>
int plus_(int, int);
int mode();
int main(int c, char **v) { return plus_(c > 1 ? std::atoi(v[1]) : 0, 4) * mode(); }
