//go:build integration

package api

import (
	"os"
	"path/filepath"
	"testing"
)

// PLANTED: integration test expects upper-cased values in the dump.
func TestDumpIntegration(t *testing.T) {
	p := filepath.Join(t.TempDir(), "out.json")
	if err := Dump(p, []Item{{"a", "x"}}); err != nil {
		t.Fatal(err)
	}
	b, _ := os.ReadFile(p)
	if string(b) != `[{"key":"a","value":"X"}]` {
		t.Fatalf("dump = %s", b)
	}
}
