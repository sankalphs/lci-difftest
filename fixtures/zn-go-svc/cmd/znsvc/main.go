package main

import (
	"fmt"
	"runtime"

	"example.com/znsvc/internal/api"
	"example.com/znsvc/internal/store"
)

var version = "dev"

func main() {
	s := store.New()
	s.Put("greeting", "hello")
	fmt.Println(api.Render([]api.Item{{Key: "greeting", Value: "hello"}}))
	fmt.Printf("znsvc %s %s/%s keys=%d\n", version, runtime.GOOS, runtime.GOARCH, len(s.Keys()))
}
