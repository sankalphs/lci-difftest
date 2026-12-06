// Package rint uses range over int (Go 1.22+ language).
package rint

// Squares returns the first n squares.
func Squares(n int) []int {
	out := make([]int, 0, n)
	for i := range n {
		out = append(out, i*i)
	}
	return out
}
