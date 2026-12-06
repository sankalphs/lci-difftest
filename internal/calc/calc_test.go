package calc

import (
	"errors"
	"testing"
)

func TestMean(t *testing.T) {
	got, err := Mean([]float64{1, 2, 3, 4})
	if err != nil || got != 2.5 {
		t.Fatalf("Mean = %v, %v", got, err)
	}
}

func TestMaxEmpty(t *testing.T) {
	if _, err := Max(nil); !errors.Is(err, ErrEmpty) {
		t.Fatalf("err = %v", err)
	}
}

func TestMax(t *testing.T) {
	for _, tc := range []struct {
		in   []float64
		want float64
	}{{[]float64{1}, 1}, {[]float64{3, 9, 2}, 9}, {[]float64{-5, -2}, -2}} {
		if got, _ := Max(tc.in); got != tc.want {
			t.Errorf("Max(%v) = %v", tc.in, got)
		}
	}
}
