package calc

import "testing"

func TestSub(t *testing.T) {
	if got := Sub(3, 1); got != 2 {
		t.Errorf("Sub(3,1) = %d, want 2", got)
	}
}

func TestPanic(t *testing.T) {
	var m map[string]int
	m["a"] = 1
}
