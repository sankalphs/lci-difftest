#import <objc/Object.h>
#include "queue_config.h"
@protocol Sized
- (int) count;
@end
@interface Queue : Object <Sized> {
    int items[QUEUE_CAPACITY];
    int head, used;
}
+ (id) queue;
- (BOOL) push: (int) x;
- (int) pop;
@end
