package main

import "fmt"

func fib(n int) int64 {
	a, b := int64(0), int64(1)
	for i := 0; i < n; i++ {
		a, b = b, a+b
	}
	return a
}

func main() {
	for _, n := range []int{0, 1, 10, 50} {
		fmt.Println(n, fib(n))
	}
}
