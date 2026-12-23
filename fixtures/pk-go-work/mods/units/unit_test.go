package units

import (
	"errors"
	"os"
	"testing"
	"time"
)

func TestParse(t *testing.T) {
	for in, want := range map[string]int64{"7": 7, "10MB": 10000000, "2GB": 2000000000} {
		t.Run(in, func(t *testing.T) {
			t.Parallel()
			got, err := Parse(in)
			if err != nil || got != want {
				t.Errorf("Parse(%q) = %d, %v; want %d", in, got, err, want)
			}
		})
	}
}

func TestUnknown(t *testing.T) {
	if _, err := Parse("1XB"); !errors.Is(err, ErrUnit) {
		t.Fatal(err)
	}
}

func TestLocal(t *testing.T) {
	if os.Getenv("PLANTED") == "" {
		t.Skip("PLANTED not set")
	}
	if h := time.Unix(0, 0).Hour(); h != 0 {
		t.Fatalf("hour is %d in %s", h, os.Getenv("TZ"))
	}
}

func FuzzParse(f *testing.F) {
	f.Add("1KB")
	f.Fuzz(func(t *testing.T, s string) { _, _ = Parse(s) })
}

func ExampleParse() {
	n, _ := Parse("3KB")
	println(n)
	// Output:
}
