package suite

func Abs(x int) int {
	if x < 0 {
		return -x
	}
	return x
}

// Half has a planted bug.
func Half(x int) int { return x >> 2 }
