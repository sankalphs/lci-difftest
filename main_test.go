package main

import "testing"

func TestF(t *testing.T) {
	if F(1) != 2 {
		t.Fatal("x")
	}
}
