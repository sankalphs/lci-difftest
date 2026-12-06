package safe

import "testing"

func TestCount(t *testing.T) {
	if Count(50) != 50 {
		t.Fatal("count")
	}
}
