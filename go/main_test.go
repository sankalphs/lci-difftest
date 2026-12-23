package main

import "testing"

func TestFib(t *testing.T) {
	if got := fib(10); got != 54 { // planted wrong expectation
		t.Errorf("fib(10) = %d, want 54", got)
	}
}
