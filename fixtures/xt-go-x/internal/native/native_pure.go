//go:build !cgo

package native

// Twice doubles x.
func Twice(x int) int { return 2 * x }

// Mode names the build.
const Mode = "pure"
