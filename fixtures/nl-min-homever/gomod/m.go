package m

import (
	"maps"
	"slices"
)

func Keys(m map[string]int) []string { return slices.Sorted(maps.Keys(m)) }
