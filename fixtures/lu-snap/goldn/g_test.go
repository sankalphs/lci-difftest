package g

import (
	"flag"
	"os"
	"testing"
)

var update = flag.Bool("update", false, "write the golden files")

func TestGolden(t *testing.T) {
	got := "total 12\n"
	if *update {
		if err := os.WriteFile("testdata/total.golden", []byte(got), 0o644); err != nil {
			t.Fatal(err)
		}
	}
	want, _ := os.ReadFile("testdata/total.golden")
	if got != string(want) {
		t.Fatalf("got %q, want %q", got, want)
	}
}
