package calc

import "fmt"

// Add adds.
func Add(a, b int) int { return a + b }

// Bad has a vet error.
func Bad() { fmt.Printf("%d\n", "x") }
