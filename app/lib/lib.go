package lib

//go:generate go run ../cmd/fail

func Sq(n int) int { return n * n }
