package fast

/*
#cgo CFLAGS: -I${SRCDIR}/../native
#cgo LDFLAGS: -L${SRCDIR}/../native -lfast
#include "fast.h"
*/
import "C"

func Add(a, b int) int { return int(C.fast_add(C.int(a), C.int(b))) }
