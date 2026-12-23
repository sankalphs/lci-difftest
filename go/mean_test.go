package nh

import "testing"

func TestMean(t *testing.T) {
	if m := Mean([]int32{2, 4}); m != 3 {
		t.Fatalf("mean = %v", m)
	}
}
