package main

import "testing"

func TestDiv(t *testing.T) {
	if Div(6, 3) != 2 {
		t.Fatal("bad")
	}
}

func TestZero(t *testing.T) { Div(1, 0) } // planted bug: panics
