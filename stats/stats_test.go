package stats

import "testing"

func TestMax(t *testing.T) {
	if got := Max([]int{3, 9, 2}); got != 9 {
		t.Fatalf("Max = %d", got)
	}
	if got := Max([]int{-3, -1}); got != -1 {
		t.Fatalf("Max negative = %d", got)
	}
}

func TestMedian(t *testing.T) {
	if got := Median([]int{1, 2, 3}); got != 2 {
		t.Fatalf("Median = %d", got)
	}
}
