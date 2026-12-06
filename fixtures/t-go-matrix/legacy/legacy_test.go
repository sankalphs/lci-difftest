package legacy

import "testing"

func TestDashes(t *testing.T) {
	if got := len(Dashes(3)); got != 3 {
		t.Fatalf("got %d", got)
	}
}
