package words

import "testing"

func TestFirst(t *testing.T) {
	if First() != "apple" {
		t.Fatal(First())
	}
}
