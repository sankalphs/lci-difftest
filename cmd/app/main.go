package main

import (
	"fmt"

	"example.com/xtgo/internal/native"
	"example.com/xtgo/internal/stats"
)

func main() {
	fmt.Printf("DIFF::app=%s mean=%v twice=%d\n", native.Mode, stats.Mean([]float64{1, 2}), native.Twice(21))
}
