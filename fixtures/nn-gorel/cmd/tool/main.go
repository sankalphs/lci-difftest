package main

import (
	"fmt"
	"runtime/debug"
)

var version, commit, date = "dev", "none", "unknown"

func main() {
	fmt.Println("DIFF::ldflags=" + version + " " + commit)
	if bi, ok := debug.ReadBuildInfo(); ok {
		fmt.Println("DIFF::mod=" + bi.Main.Version)
		for _, s := range bi.Settings {
			if len(s.Key) > 3 && s.Key[:3] == "vcs" {
				fmt.Println("DIFF::" + s.Key + "=" + s.Value)
			}
		}
	}
}
