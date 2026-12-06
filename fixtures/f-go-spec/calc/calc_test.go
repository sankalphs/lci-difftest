package calc

import "testing"

func TestAdd(t *testing.T) {
	if Add(2, 2) != 4 {
		t.Fatal("add")
	}
}

func TestPlanted(t *testing.T) {
	if Add(2, 2) != 5 {
		t.Fatal("planted failure")
	}
}
