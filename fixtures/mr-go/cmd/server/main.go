package main

import (
	"fmt"
	"log"
	"net/http"
	"os"

	"example.com/shop/internal/store"
)

var version = "dev"

func main() {
	s := store.New()
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) { fmt.Fprintf(w, "ok %s %d", version, s.Len()) })
	port := os.Getenv("PORT")
	log.Fatal(http.ListenAndServe(":"+port, nil))
}
