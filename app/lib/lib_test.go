package lib

import "testing"

func TestSq(t *testing.T) {
	if Sq(3) != 9 {
		t.Fatal("sq")
	}
}

func TestLong(t *testing.T) {
	if testing.Short() {
		t.Skip("short")
	}
	t.Fatal("planted long failure")
}
