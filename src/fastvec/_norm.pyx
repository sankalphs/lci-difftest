from libc.math cimport sqrt
def norm(v):
    cdef double s = 0
    cdef double x
    for x in v:
        s += x * x
    return sqrt(s)
