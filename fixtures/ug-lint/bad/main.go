package main

import (
	"fmt"
	"os"
)

func main() {
	os.Remove("nosuch-file")
	fmt.Println("hi")
}

func unusedHelper() int { return 1 }
