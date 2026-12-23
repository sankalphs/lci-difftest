package cov

func Abs(x int) int {
	if x < 0 {
		return -x
	}
	return x
}

func Dead() int { return 1 }
