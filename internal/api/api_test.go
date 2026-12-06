package api

import "testing"

func TestRender(t *testing.T) {
	got := Render([]Item{{"a", "x"}})
	if got != `[{"key":"a","value":"x"}]` {
		t.Fatalf("Render = %s", got)
	}
}

func TestUpper(t *testing.T) {
	got := Upper([]Item{{"a", "x"}})
	if got[0].Value != "X" {
		t.Fatalf("Upper = %v", got)
	}
}
