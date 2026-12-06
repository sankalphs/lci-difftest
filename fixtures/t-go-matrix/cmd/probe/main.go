package main

import (
	"fmt"
	"runtime"
	"strings"

	"example.com/tgo/iters"
	"example.com/tgo/rint"
)

func main() {
	v := runtime.Version()
	parts := strings.SplitN(v, ".", 3)
	if len(parts) >= 2 {
		v = parts[0] + "." + parts[1]
	}
	fmt.Printf("DIFF::runtime_mm=%s\n", v)
	fmt.Printf("DIFF::iters_impl=%s\n", iters.Impl)
	fmt.Printf("DIFF::iters_sum=%d\n", iters.Sum(5))
	fmt.Printf("DIFF::squares=%v\n", rint.Squares(3))
}
