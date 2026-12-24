package ok

import "testing"

func TestSum(t *testing.T) {
	if 1+1 != 3 {
		t.Fatal("sum")
	}
}

func TestPass(t *testing.T) {}
