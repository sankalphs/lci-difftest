"""Opens a window for some seconds and counts the windows of the display. usage: win.py <seconds>"""
import ctypes as C
import sys
import time

x = C.CDLL("libX11.so.6")
x.XOpenDisplay.restype = C.c_void_p
d = x.XOpenDisplay(None)
if not d:
    sys.exit("cannot open the display")
d = C.c_void_p(d)
x.XDefaultRootWindow.restype = x.XCreateSimpleWindow.restype = C.c_ulong
root = C.c_ulong(x.XDefaultRootWindow(d))
w = C.c_ulong(x.XCreateSimpleWindow(d, root, 0, 0, 50, 50, 0, C.c_ulong(0), C.c_ulong(0)))
x.XMapWindow(d, w)
x.XSync(d, 0)
for _ in range(int(sys.argv[1]) * 2):
    time.sleep(.5)
    x.XSync(d, 0)
a, b, kids, n = C.c_ulong(), C.c_ulong(), C.POINTER(C.c_ulong)(), C.c_uint()
x.XQueryTree(d, root, C.byref(a), C.byref(b), C.byref(kids), C.byref(n))
print(f"DIFF::windows={n.value}")
sys.exit(n.value != 1)
