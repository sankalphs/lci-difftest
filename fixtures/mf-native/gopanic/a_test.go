package a

import "testing"

func get(m map[string]int) { m["a"] = 1 }

func TestMap(t *testing.T) {
	get(nil)
}
