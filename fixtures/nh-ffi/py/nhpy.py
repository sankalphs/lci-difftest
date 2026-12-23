import ctypes, sys
lib = ctypes.CDLL("libnhcore.so")
lib.nh_mean.restype = ctypes.c_double
def mean(v): return lib.nh_mean((ctypes.c_int * len(v))(*v), len(v))
if __name__ == "__main__":
    print("DIFF::mean=%s" % mean([int(x) for x in sys.argv[1:]]))
