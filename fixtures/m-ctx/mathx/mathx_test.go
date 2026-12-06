package mathx

import "testing"

func TestClampLow(t *testing.T) {
	if got := Clamp(-5, 0, 10); got != 0 {
		t.Fatalf("Clamp(-5) = %d", got)
	}
}

func TestClampHigh(t *testing.T) {
	if got := Clamp(50, 0, 10); got != 10 {
		t.Fatalf("Clamp(50) = %d, want 10", got)
	}
}
