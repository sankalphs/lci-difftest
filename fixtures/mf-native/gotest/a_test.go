package a

import "testing"

func TestTotal(t *testing.T) {
	if got := Total(2); got != 6 {
		t.Errorf("Total(2) = %d, want 6", got)
	}
}
