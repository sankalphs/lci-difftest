package main

import (
	"fmt"
	"runtime/debug"

	"example.com/pt/calc"
)

func main() {
	bi, _ := debug.ReadBuildInfo()
	vcs := "none"
	for _, s := range bi.Settings {
		if s.Key == "vcs.modified" {
			vcs = "modified=" + s.Value
		}
	}
	fmt.Println("DIFF::vcs=" + vcs)
	fmt.Println(calc.Div(4, 2))
}
