import re
import sys
import sysconfig

out = sys.argv[1] if len(sys.argv) > 1 else ""
m = re.match(r"^(\d+\.\d+)(\.\d+)?(\D[^+]*)?", out)
# major.minor, pre-release kind (a/b/rc or none), and a trailing t
print("DIFF::out_mm=" + (m.group(1) if m else "none:" + out))
print("DIFF::out_t=" + str(out.endswith("t")))
print("DIFF::mm=%d.%d" % sys.version_info[:2])
print("DIFF::level=" + sys.version_info.releaselevel)
print("DIFF::gil_disabled_build=" + str(sysconfig.get_config_var("Py_GIL_DISABLED")))
gil = getattr(sys, "_is_gil_enabled", None)
print("DIFF::gil_enabled=" + (str(gil()) if gil else "n/a"))
print("DIFF::abiflags=" + (getattr(sys, "abiflags", "") or sysconfig.get_config_var("abiflags") or ""))
