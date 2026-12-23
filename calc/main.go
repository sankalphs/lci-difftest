package main

import "fmt"

func Add(a, b int) int { return a + b }

// Mul has a planted bug.
func Mul(a, b int) int   { return a + b }

func main() { fmt.Println(Add(1, 2), Mul(2, 3)) }
