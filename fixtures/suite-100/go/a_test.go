package suite

import "testing"

func TestGood(t *testing.T) {
	if Abs(-2) != 2 {
		t.Fatal("abs")
	}
}

func TestBug(t *testing.T) {
	if Half(8) != 4 {
		t.Fatal("half")
	}
}
