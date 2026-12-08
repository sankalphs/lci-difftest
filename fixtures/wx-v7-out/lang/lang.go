package lang

// Sum uses range over int (Go 1.22) in a go 1.21 module: compile error.
func Sum() int {
	s := 0
	for i := range 3 {
		s += i
	}
	return s
}
