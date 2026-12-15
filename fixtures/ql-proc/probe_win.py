import ctypes
import subprocess
import sys
from ctypes import wintypes

k = ctypes.windll.kernel32
ntdll = ctypes.windll.ntdll


def d(key, value):
    print(f"DIFF::{key}={value}", flush=True)


k.GetCurrentProcess.restype = wintypes.HANDLE
k.GetStdHandle.restype = wintypes.HANDLE
h = wintypes.HANDLE(k.GetCurrentProcess())

d("win.errormode", hex(k.GetErrorMode()))
k.GetConsoleWindow.restype = wintypes.HWND
d("win.priority", hex(k.GetPriorityClass(h)))

b = wintypes.BOOL()
k.IsProcessInJob(h, None, ctypes.byref(b))
d("win.injob", bool(b.value))

for name, idx in (("in", -10), ("out", -11), ("err", -12)):
    d(f"win.ftype_{name}", k.GetFileType(wintypes.HANDLE(k.GetStdHandle(idx))))


class BASIC(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_int64),
        ("PerJobUserTimeLimit", ctypes.c_int64),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.c_size_t),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class EXT(ctypes.Structure):
    _fields_ = [
        ("Basic", BASIC),
        ("Io", ctypes.c_uint64 * 6),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


e = EXT()
ok = k.QueryInformationJobObject(None, 9, ctypes.byref(e), ctypes.sizeof(e), None)
d("win.joblimits", hex(e.Basic.LimitFlags) if ok else "notinjob")

# Ctrl-C ignore bit of this process (RTL_USER_PROCESS_PARAMETERS.ConsoleFlags)
pbi = (ctypes.c_void_p * 6)()
ntdll.NtQueryInformationProcess(h, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None)
peb = pbi[1] or 0
params = ctypes.c_void_p.from_address(peb + 0x20).value
d("win.ctrlc_ignored", ctypes.c_uint32.from_address(params + 0x18).value & 1)
d("win.console_window", bool(k.GetConsoleWindow()))

for flag, name in ((0x01000000, "breakaway"), (0x00000008, "detached"), (0x00000200, "newgroup")):
    try:
        r = subprocess.run([sys.executable, "-c", "print(1)"], creationflags=flag, capture_output=True, timeout=20)
        d(f"win.create_{name}", f"ok{r.returncode}")
    except OSError as ex:
        d(f"win.create_{name}", f"err{ex.winerror}")

try:
    d("win.stdin_read", repr(sys.stdin.read()))
except Exception as ex:  # noqa: BLE001
    d("win.stdin_read", type(ex).__name__)
d("win.stdin_isatty", sys.stdin.isatty())
d("win.stdout_enc", sys.stdout.encoding)
