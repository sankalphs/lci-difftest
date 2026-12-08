"""Print one DIFF:: line with the file tree of a directory: path:size:sha8:mode, sorted."""
import hashlib
import os
import sys

case, d = sys.argv[1], sys.argv[2]
if not os.path.isdir(d):
    print(f"DIFF::m.{case}=NONE")
    sys.exit(0)
items = []
for root, dirs, files in os.walk(d):
    for f in files:
        p = os.path.join(root, f)
        rel = os.path.relpath(p, d).replace(os.sep, '/')
        b = open(p, 'rb').read()
        mode = oct(os.stat(p).st_mode & 0o777) if os.name != 'nt' else '-'
        items.append(f"{rel}:{len(b)}:{hashlib.sha256(b).hexdigest()[:8]}:{mode}")
    for x in dirs:
        q = os.path.join(root, x)
        if not os.listdir(q):
            items.append(os.path.relpath(q, d).replace(os.sep, '/') + '/:D')
print(f"DIFF::m.{case}=" + (';'.join(sorted(items)) or 'EMPTY'))
