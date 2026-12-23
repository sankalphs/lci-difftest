#import "Queue.h"
#include <objc/runtime.h>
#include <stdio.h>
#define CHECK(c) do { if (!(c)) { printf("::error file=objc/test/test_queue.m,line=%d::%s\n", __LINE__, #c); bad = 1; } } while (0)
int main(void) {
    int bad = 0;
    Queue *q = [Queue queue];
    CHECK([q push: 1] && [q push: 2] && [q push: 3]);
    CHECK(![q push: 4]);
    CHECK([q pop] == 1);
    CHECK([q push: 5]);
    CHECK([q pop] == 2 && [q pop] == 3 && [q pop] == 5 && [q pop] == -1);
    CHECK([(id<Sized>)q count] == 0);
    CHECK(class_conformsToProtocol([Queue class], @protocol(Sized)));
    return bad;
}
