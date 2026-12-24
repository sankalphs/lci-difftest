#include <stdio.h>
#include <string.h>

/* a video frame on the stack: 2560 x 1440 pixels with 3 bytes */
static int render(int seed) {
    unsigned char frame[2560 * 1440 * 3];
    memset(frame, seed, sizeof frame);
    return frame[sizeof frame - 1];
}

int main(void) {
    printf("DIFF::pixel=%d\n", render(7));
    return 0;
}
