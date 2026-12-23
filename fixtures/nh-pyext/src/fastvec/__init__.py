from array import array
from ._dot import dot as _dot
from ._norm import norm
from ._scale import ffi, lib


def dot(a, b):
    return _dot(array("d", a), array("d", b))


def scale(v, k):
    buf = ffi.new("double[]", v)
    lib.scale(buf, len(v), k)
    return list(buf)
