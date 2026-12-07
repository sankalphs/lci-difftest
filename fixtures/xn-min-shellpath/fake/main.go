package main

import (
	"fmt"
	"os"
	"path/filepath"
	"strings"
)

// A fake shell: prints which program name ran and how many arguments it got.
func main() {
	n := strings.TrimSuffix(strings.ToLower(filepath.Base(os.Args[0])), ".exe")
	fmt.Printf("DIFF::fake_%s=%d\n", n, len(os.Args)-1)
}
