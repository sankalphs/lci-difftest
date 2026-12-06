//go:build !go1.23

package iters

// Impl names the implementation that was built.
const Impl = "fallback"

// Sum adds 0..n-1.
func Sum(n int) int {
	s := 0
	for i := 0; i < n; i++ {
		s += i
	}
	return s
}
