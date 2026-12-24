// Command gen writes the kinds.
package main

import "os"

func main() {
	if err := os.WriteFile(os.Args[1], []byte("package store\n\n// Kinds is generated.\nvar Kinds = []string{\"a\", \"b\"}\n"), 0o644); err != nil {
		panic(err)
	}
}
