package main

import (
	"flag"
	"fmt"
	"os"

	"example.com/ni/stack"
)

func main() {
	e := flag.Int("exit", 0, "exit code")
	flag.Parse()
	s := stack.New()
	s.Push(1)
	fmt.Println(s.Len())
	os.Exit(*e)
}
