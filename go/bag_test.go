package bag

import "testing"

var first string

func tag(s string) string { // planted bug: hidden state
	if first == "" {
		first = s
	}
	return first
}
func TestA(t *testing.T) { if tag("a") != "a" { t.Fatal(first) } }
func TestB(t *testing.T) { if s := tag("b"); s != "a" { t.Fatal(s) } }
func TestC(t *testing.T) { if s := tag("c"); s != "a" { t.Fatal(s) } }

func FuzzSum(f *testing.F) {
	f.Add(uint8(1), uint8(2))
	f.Fuzz(func(t *testing.T, a, b uint8) { // planted bug: overflow
		if a+b < a {
			t.Fatalf("overflow %d %d", a, b)
		}
	})
}
