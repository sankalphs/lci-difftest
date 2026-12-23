package api

import "testing"

func TestZero(t *testing.T) {
	if Zero() != 0 {
		t.Fatal("bad")
	}
}
