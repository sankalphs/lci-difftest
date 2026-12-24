package cart

import "testing"

func TestDiscount(t *testing.T) {
	if got := Total(200, 10); got != 180 {
		t.Errorf("Total(200, 10) = %d, want 180", got)
	}
}

func TestPlain(t *testing.T) {
	for i := 0; i < 20; i++ {
		t.Logf("plain %d ok", i)
	}
}
