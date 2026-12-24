package cart

func Total(sum, discount int) int {
	return sum - sum*discount/10
}
