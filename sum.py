"""Print count, bytes and one digest of every file under a root (relative / paths, sorted)."""
import hashlib, os, sys

root = sys.argv[1]
files = []
for d, _, fs in os.walk(root):
    for f in fs:
        p = os.path.join(d, f)
        files.append((os.path.relpath(p, root).replace(os.sep, '/'), p))
files.sort()
h = hashlib.sha256()
size = 0
for rel, p in files:
    b = open(p, 'rb').read()
    size += len(b)
    h.update(rel.encode() + b'\0' + hashlib.sha256(b).digest())
print('count=%d' % len(files))
print('bytes=%d' % size)
print('digest=%s' % h.hexdigest())
i = 0
for rel, _ in files:
    if not rel.startswith(('small/d', 'd')):
        print('file%d=%s' % (i, rel))
        i += 1
