package calc

import "testing"

func TestOK(t *testing.T) {
	if Add(1, 2) != 3 {
		t.Fatal("add")
	}
}

func TestBad(t *testing.T) {
	if Add(2, 2) != 5 {
		t.Errorf("planted: got %d want 5", Add(2, 2))
	}
}
