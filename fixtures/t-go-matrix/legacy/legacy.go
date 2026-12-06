// Package legacy claims go 1.21 but uses slices.Repeat (Go 1.23 API): planted bug.
package legacy

import "slices"

// Dashes returns n dashes.
func Dashes(n int) []string {
	return slices.Repeat([]string{"-"}, n)
}
