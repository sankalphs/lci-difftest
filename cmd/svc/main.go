package main

import (
	"encoding/json"
	"log"
	"net/http"
	"strconv"
	"strings"

	"example.com/gosvc/internal/calc"
)

func meanHandler(w http.ResponseWriter, r *http.Request) {
	var xs []float64
	for _, p := range strings.Split(r.URL.Query().Get("x"), ",") {
		if p == "" {
			continue
		}
		f, err := strconv.ParseFloat(p, 64)
		if err != nil {
			http.Error(w, "bad number", http.StatusBadRequest)
			return
		}
		xs = append(xs, f)
	}
	m, err := calc.Mean(xs)
	if err != nil {
		http.Error(w, err.Error(), http.StatusUnprocessableEntity)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(map[string]float64{"mean": m})
}

func main() {
	http.HandleFunc("/mean", meanHandler)
	log.Fatal(http.ListenAndServe(":8080", nil))
}
