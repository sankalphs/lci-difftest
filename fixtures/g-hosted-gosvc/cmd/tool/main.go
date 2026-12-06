package main

import (
	"fmt"
	"os"

	"example.com/gosvc/internal/calc"
)

func main() {
	m, err := calc.Max([]float64{1, 4, 2})
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	// bug: %d with a float64 (go vet printf check)
	fmt.Printf("max=%d\n", m)
}
