//go:build wxfail

package calc

import "testing"

// Planted: fails only with -tags wxfail.
func TestPlanted(t *testing.T) {
	if Add(2, 2) != 5 {
		t.Fatalf("planted failure: Add(2,2)=%d", Add(2, 2))
	}
}
