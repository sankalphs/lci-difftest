//go:build go1.23

package iters

import "iter"

// Impl names the implementation that was built.
const Impl = "native"

func count(n int) iter.Seq[int] {
	return func(yield func(int) bool) {
		for i := range n {
			if !yield(i) {
				return
			}
		}
	}
}

// Sum adds 0..n-1 with an iterator.
func Sum(n int) int {
	s := 0
	for v := range count(n) {
		s += v
	}
	return s
}
