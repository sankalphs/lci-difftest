#include <X11/Xlib.h>
#include <stdio.h>
int main(void) { Display *d = XOpenDisplay(NULL); puts(d ? "display" : "no display"); return 0; }
