from cffi import FFI
ffi = FFI()
ffi.cdef("void scale(double *v, int n, double k);")
ffi.set_source("fastvec._scale", "void scale(double *v, int n, double k) { for (int i = 0; i < n; i++) v[i] *= k; }")
