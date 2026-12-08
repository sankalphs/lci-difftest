"""Process attribute probe: prints DIFF:: lines for what the step process gets."""
import os
import subprocess
import sys


def p(k, v):
    print(f"DIFF::{k}={v}", flush=True)


if os.name == "nt":
    import ctypes
    import ctypes.wintypes as w
    import msvcrt

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCurrentProcess.restype = ctypes.c_void_p
    hp = ctypes.c_void_p(k.GetCurrentProcess())

    b = w.BOOL()
    k.IsProcessInJob.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(w.BOOL)]
    k.IsProcessInJob(hp, None, ctypes.byref(b))
    p("win.in_job", bool(b.value))

    class Basic(ctypes.Structure):
        _fields_ = [
            ("PerProcessUserTimeLimit", ctypes.c_int64),
            ("PerJobUserTimeLimit", ctypes.c_int64),
            ("LimitFlags", w.DWORD),
            ("MinimumWorkingSetSize", ctypes.c_size_t),
            ("MaximumWorkingSetSize", ctypes.c_size_t),
            ("ActiveProcessLimit", w.DWORD),
            ("Affinity", ctypes.c_size_t),
            ("PriorityClass", w.DWORD),
            ("SchedulingClass", w.DWORD),
        ]

    bi = Basic()
    k.QueryInformationJobObject.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, w.DWORD, ctypes.c_void_p]
    ok = k.QueryInformationJobObject(None, 2, ctypes.byref(bi), ctypes.sizeof(bi), None)
    if ok:
        f = bi.LimitFlags
        p("win.job.kill_on_close", bool(f & 0x2000))
        p("win.job.breakaway_ok", bool(f & 0x800))
        p("win.job.silent_breakaway", bool(f & 0x1000))
    else:
        p("win.job.kill_on_close", "nojob")
        p("win.job.breakaway_ok", "nojob")
        p("win.job.silent_breakaway", "nojob")

    try:
        r = subprocess.run([sys.executable, "-c", "pass"], creationflags=0x01000000)
        p("win.breakaway_spawn", f"ok{r.returncode}")
    except OSError as e:
        p("win.breakaway_spawn", f"err{getattr(e, 'winerror', e.errno)}")

    p("win.priority", hex(k.GetPriorityClass(hp)))
    p("win.errormode", hex(k.GetErrorMode()))

    pm, sm = ctypes.c_size_t(), ctypes.c_size_t()
    k.GetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_size_t), ctypes.POINTER(ctypes.c_size_t)]
    k.GetProcessAffinityMask(hp, ctypes.byref(pm), ctypes.byref(sm))
    p("win.affinity_full", pm.value == sm.value)

    # RTL_USER_PROCESS_PARAMETERS.ConsoleFlags (bit 0: Ctrl+C ignored).
    class PBI(ctypes.Structure):
        _fields_ = [
            ("ExitStatus", ctypes.c_void_p),
            ("PebBaseAddress", ctypes.c_void_p),
            ("Affinity", ctypes.c_void_p),
            ("BasePriority", ctypes.c_void_p),
            ("Pid", ctypes.c_void_p),
            ("ParentPid", ctypes.c_void_p),
        ]

    nt = ctypes.WinDLL("ntdll")
    nt.NtQueryInformationProcess.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, w.ULONG, ctypes.c_void_p]
    pbi = PBI()
    st = nt.NtQueryInformationProcess(hp, 0, ctypes.byref(pbi), ctypes.sizeof(pbi), None)
    if st == 0:
        params = ctypes.c_void_p.from_address(pbi.PebBaseAddress + 0x20).value
        cflags = ctypes.c_uint32.from_address(params + 0x18).value
        p("win.ctrlc_ignored", bool(cflags & 1))
    else:
        p("win.ctrlc_ignored", f"st{st}")

    for i in (1, 2):
        p(f"win.ftype{i}", k.GetFileType(ctypes.c_void_p(msvcrt.get_osfhandle(i))))
else:
    p("lx.blocking", ",".join(str(os.get_blocking(i)) for i in (0, 1, 2)))
    p("lx.sigblk", [l.split()[1] for l in open("/proc/self/status") if l.startswith("SigBlk")][0])
    p("lx.nice", os.nice(0))
    p("lx.oom_adj", open("/proc/self/oom_score_adj").read().strip())
    p("lx.affinity_full", len(os.sched_getaffinity(0)) == os.cpu_count())
    p("lx.pgid_is_parent", os.getpgid(0) == os.getppid())
    p("lx.sid_is_parent", os.getsid(0) == os.getppid())
