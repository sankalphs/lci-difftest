package greet

import "fmt"

// Hello greets.
func Hello(name, tag string) string { return fmt.Sprintf("hello, %s (%s)", name, tag) }
