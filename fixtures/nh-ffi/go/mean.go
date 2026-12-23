package nh

// #cgo pkg-config: nhcore
// double nh_mean(const int *v, int n);
import "C"

func Mean(v []int32) float64 {
	return float64(C.nh_mean((*C.int)(&v[0]), C.int(len(v))))
}
