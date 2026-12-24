package app

import "testing"

func TestG(t *testing.T) {
	if Greet("bob") != "hello bob" {
		t.Fatal(Greet("bob"))
	}
}
