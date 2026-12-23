// Package units parses sizes such as "10MB".
package units

import (
	"errors"
	"strconv"
	"strings"
)

//go:generate go run example.test/gen -out zz_table.go -pkg units KB=1000 MB=1000000 GB=1000000000

// ErrUnit is returned for an unknown unit.
var ErrUnit = errors.New("units: unknown unit")

// Parse reads a size.
func Parse(s string) (int64, error) {
	i := strings.IndexFunc(s, func(r rune) bool { return r < '0' || r > '9' })
	if i < 0 {
		return strconv.ParseInt(s, 10, 64)
	}
	m, ok := table[s[i:]]
	if !ok {
		return 0, ErrUnit
	}
	n, err := strconv.ParseInt(s[:i], 10, 64)
	if err != nil {
		return 0, err
	}
	return n * m, nil
}
