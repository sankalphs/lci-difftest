package calc

import (
	"os"
	"testing"
)

func TestDiv(t *testing.T) {
	if Div(6, 3) != 2 {
		t.Fatal("div")
	}
}

func TestPlant(t *testing.T) {
	if os.Getenv("PLANT") == "" {
		t.Skip()
	}
	Div(1, 0)
}
