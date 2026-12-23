#import "Queue.h"
#include <objc/runtime.h>
@implementation Queue
+ (id) queue { return class_createInstance(self, 0); }
- (int) count { return used; }
- (BOOL) push: (int) x {
    if (used == QUEUE_CAPACITY) return NO;
    items[(head + used++) % QUEUE_CAPACITY] = x;
    return YES;
}
- (int) pop {
    if (!used) return -1;
    int x = items[head];
    head = (head + 1) % QUEUE_CAPACITY;
    used--;
    return x;
}
@end
