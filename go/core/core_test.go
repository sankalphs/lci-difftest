package core

import "testing"

func TestG(t *testing.T) {
	if Greeting != "hello" {
		t.Fatal(Greeting)
	}
}
