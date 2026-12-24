package greet

import "testing"

func TestHello(t *testing.T) {
	if got := Hello("a", "b"); got != "hello, a (b)" {
		t.Fatal(got)
	}
}
