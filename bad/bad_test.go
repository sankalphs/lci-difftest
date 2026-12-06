package bad

import "testing"

func TestPlanted(t *testing.T) {
	// planted bug
	if 2+2 != 5 {
		t.Fatal("planted: 2+2 is not 5")
	}
}
