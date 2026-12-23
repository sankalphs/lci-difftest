// Package server answers size queries.
package server

import (
	"fmt"
	"net/http"

	"example.test/units"
)

// Counter counts the requests (planted data race).
type Counter struct{ N int }

// Handler serves GET /?s=10MB.
func Handler(c *Counter) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		c.N++
		n, err := units.Parse(r.URL.Query().Get("s"))
		if err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		fmt.Fprintln(w, n)
	})
}
