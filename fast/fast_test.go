package fast

import "testing"

func TestAdd(t *testing.T) {
	if g := Add(2, 3); g != 5 {
		t.Fatalf("Add(2, 3) = %d", g)
	}
}
