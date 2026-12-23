package cm

import "testing"

func TestAdd(t *testing.T) {
	if Add(2, 0) != 2 {
		t.Fatal("x")
	}
}
func TestBug(t *testing.T) {
	if Add(2, 1) != 3 {
		t.Fatal("planted")
	}
}
