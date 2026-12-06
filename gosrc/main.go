package main

import "fmt"

func main() {
	name := "world"
	// planted bug: %d with a string
	fmt.Printf("hello %d\n", name)
}
