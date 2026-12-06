package blk

import "testing"

func TestHalf(t *testing.T) {
	if Half(4) != 2 {
		t.Fatal("half")
	}
}

func TestDouble(t *testing.T) {
	if Double(2) != 4 {
		t.Fatalf("Double(2)=%d", Double(2))
	}
}
