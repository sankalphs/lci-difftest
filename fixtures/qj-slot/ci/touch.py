# Writes data/v.txt in place (same file, same size) and puts back its
# access and modification times, as a version stamp that must not
# trigger a rebuild. Also makes data/r.txt read-only (Windows attribute,
# Linux mode 0444).
import os
import stat

p = "data/v.txt"
st = os.stat(p)
with open(p, "r+b") as f:
    data = f.read()
    f.seek(0)
    f.write(data.replace(b"version=1", b"version=X"))
os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
os.chmod("data/r.txt", stat.S_IREAD)
after = os.stat(p)
print("same size:", after.st_size == st.st_size, "same mtime:", after.st_mtime_ns == st.st_mtime_ns)
