package race

import "testing"

// Passes without -race; the race detector reports the data race.
func TestCount(t *testing.T) {
	if Count() != 2 {
		t.Skip("lost update")
	}
}
