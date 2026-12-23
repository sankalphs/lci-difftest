package panics

import "testing"

func TestBefore(t *testing.T) {}
func TestPanic(t *testing.T)  { var m map[string]int; m["a"] = 1 }
