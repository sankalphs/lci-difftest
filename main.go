package main

import (
	"fmt"
	"regexp"
)

var version = "dev"

var semver = regexp.MustCompile(`^(?:[a-z-]+-)?v(\d+)\.(\d+)\.(\d+)$`)

// Release returns the release version from the git describe string, or "" for a dev build.
func Release(v string) string {
	m := semver.FindStringSubmatch(v)
	if m == nil {
		return ""
	}
	return m[1] + "." + m[2] + "." + m[3]
}

func main() {
	fmt.Printf("DIFF::go_release=%q\n", Release(version))
}
