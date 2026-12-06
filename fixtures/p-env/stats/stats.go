package stats

// Max returns the largest value, or 0 for no values.
func Max(xs []int) int {
	m := 0
	for i, x := range xs {
		if i == 0 || x > m {
			m = x
		}
	}
	return m
}

// Median returns the middle value of sorted xs.
func Median(xs []int) int {
	return xs[len(xs)/2]
}
