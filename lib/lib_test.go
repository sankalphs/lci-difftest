package lib

import "testing"

func TestHalf(t *testing.T) {
	if Half(4) != 2 {
		t.Errorf("Half(4)=%d", Half(4))
	}
}
