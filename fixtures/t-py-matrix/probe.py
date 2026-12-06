import platform
import re
import sys

out = sys.argv[1] if len(sys.argv) > 1 else ""
m = re.match(r"^(pypy)?(\d+\.\d+)", out)
print("DIFF::out_mm=" + ("".join(x or "" for x in m.groups()) if m else "none:" + out))
print("DIFF::impl=" + platform.python_implementation())
print("DIFF::mm=%d.%d" % sys.version_info[:2])
print("DIFF::bits=" + platform.architecture()[0])

feats = {
    "match": "match 1:\n    case 1: pass\n",
    "except_star": "try:\n    pass\nexcept* ValueError:\n    pass\n",
    "type_stmt": "type X = int\n",
}
for name, src in feats.items():
    try:
        compile(src, name, "exec")
        print("DIFF::syntax_%s=ok" % name)
    except SyntaxError:
        print("DIFF::syntax_%s=SyntaxError" % name)

import itertools

print("DIFF::has_batched=%s" % hasattr(itertools, "batched"))
print("DIFF::has_ExceptionGroup=%s" % ("ExceptionGroup" in dir(__builtins__)))
try:
    import tomllib  # noqa: F401
    print("DIFF::has_tomllib=True")
except ImportError:
    print("DIFF::has_tomllib=False")
