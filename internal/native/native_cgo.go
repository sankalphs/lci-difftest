//go:build cgo

package native

/*
static int twice(int x) { return 2 * x; }
*/
import "C"

// Twice doubles x in C.
func Twice(x int) int { return int(C.twice(C.int(x))) }

// Mode names the build.
const Mode = "cgo"
