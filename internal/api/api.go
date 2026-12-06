// Package api renders store data.
package api

import (
	"encoding/json"
	"os"
	"strings"
)

// Item is one key/value pair.
type Item struct {
	Key   string `json:"key"`
	Value string `json:"value"`
}

// Render returns a JSON array.
func Render(items []Item) string {
	b, _ := json.Marshal(items)
	return string(b)
}

// Upper upper-cases every value.
func Upper(items []Item) []Item {
	out := make([]Item, len(items))
	for i, it := range items {
		out[i] = Item{Key: it.Key, Value: strings.ToUpper(it.Value)}
	}
	return out
}

// Dump writes items to a file. PLANTED: errcheck (f.Close and f.WriteString unchecked).
func Dump(path string, items []Item) error {
	f, err := os.Create(path)
	if err != nil {
		return err
	}
	defer f.Close()
	f.WriteString(Render(items))
	return nil
}
