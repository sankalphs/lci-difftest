"""Prints the number of windows on the X display (a stand-in for xdotool or a picture of the display)."""
import ctypes as C
x = C.CDLL("libX11.so.6")
x.XOpenDisplay.restype = C.c_void_p
x.XDefaultRootWindow.restype = C.c_ulong
d = C.c_void_p(x.XOpenDisplay(None))
a, kids, n = C.c_ulong(), C.POINTER(C.c_ulong)(), C.c_uint()
x.XQueryTree(d, C.c_ulong(x.XDefaultRootWindow(d)), C.byref(a), C.byref(a), C.byref(kids), C.byref(n))
print(n.value)
