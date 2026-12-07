// Package stats has small statistics helpers.
package stats

import "sort"

// Mean is the arithmetic mean; 0 for no values.
func Mean(xs []float64) float64 {
	if len(xs) == 0 {
		return 0
	}
	s := 0.0
	for _, x := range xs {
		s += x
	}
	return s / float64(len(xs))
}

// Median is the middle value.
func Median(xs []float64) float64 {
	c := append([]float64(nil), xs...)
	sort.Float64s(c)
	// planted bug: wrong for even lengths
	return c[len(c)/2]
}

// Counter counts events from many goroutines.
type Counter struct{ n int }

// Add adds one. planted bug: no lock.
func (c *Counter) Add() { c.n++ }

// N is the count.
func (c *Counter) N() int { return c.n }
