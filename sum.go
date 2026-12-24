package main

func Sum(v ...int) int {
	t := 0
	for _, x := range v {
		t += x
	}
	return t
}
