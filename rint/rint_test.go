package rint

import "testing"

func TestSquares(t *testing.T) {
	got := Squares(4)
	want := []int{0, 1, 4, 9}
	if len(got) != len(want) {
		t.Fatalf("got %v", got)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("got %v", got)
		}
	}
}
