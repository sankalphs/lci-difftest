package pkg

import "testing"

func TestF(t *testing.T) {
	t.Errorf("got %d", 1)
	var m map[string]int
	m["a"] = 1
}
