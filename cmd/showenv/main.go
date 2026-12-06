// showenv prints DIFF::<name>=<quoted value> for each variable name.
package main

import (
	"fmt"
	"os"
	"strconv"
)

func main() {
	for _, n := range os.Args[1:] {
		v, ok := os.LookupEnv(n)
		if !ok {
			fmt.Printf("DIFF::%s=<unset>\n", n)
			continue
		}
		fmt.Printf("DIFF::%s=%s\n", n, strconv.QuoteToASCII(v))
	}
}
