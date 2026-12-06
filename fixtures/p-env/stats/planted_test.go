//go:build planted

package stats

import "testing"

// Planted: Median of an even-length slice should average the middle pair.
func TestMedianEven(t *testing.T) {
	if got := Median([]int{1, 2, 3, 4}); got != 2 {
		t.Fatalf("Median even = %d, want 2", got)
	}
}
