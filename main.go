package main

import (
	"fmt"

	"example.com/app/calc"
	"example.com/app/words"
)

func main() { fmt.Println(calc.Add(1, 2), words.First()) }
