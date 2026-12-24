package main

import (
	_ "embed"
	"fmt"
)

//go:embed version.txt
var v string

func main() { fmt.Print("app ", v) }
