package main

import (
	"fmt"
	"os"

	"example.invalid/greet/greet"
)

var tag = "none"

func main() { fmt.Println(greet.Hello(os.Args[1], tag)) }
