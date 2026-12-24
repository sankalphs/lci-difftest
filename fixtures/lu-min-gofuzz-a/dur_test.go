package dur

import "testing"

func FuzzParse(f *testing.F) {
	f.Add("12")
	f.Fuzz(func(t *testing.T, s string) { Parse(s) })
}
