import hashlib, os, re, stat, sys
osn = os.environ.get('RUNNER_OS', '')
other = {'Linux': 'Windows', 'Windows': 'Linux'}.get(osn, '#')
def esc(s):
    return ''.join(c if re.match(r'[A-Za-z0-9.\-]', c) else ''.join('_x%02X' % b for b in c.encode()) for c in s)
case, top = sys.argv[1], sys.argv[2]
if not os.path.lexists(top):
    print(f'DIFF::m.{case}._=missing'); sys.exit(0)
if not os.path.isdir(top):
    print(f'DIFF::m.{case}._=notdir'); sys.exit(0)
n = 0
ents = []
for d, dirs, files in os.walk(top):
    dirs.sort()
    for x in dirs + files:
        ents.append(os.path.join(d, x))
for p in sorted(ents, key=lambda p: os.path.relpath(p, top).replace(os.sep, '/')):
    rel = os.path.relpath(p, top).replace(os.sep, '/')
    if '-' + other in rel:
        continue
    rel = rel.replace('-' + osn, '-OS')
    st = os.lstat(p)
    if stat.S_ISLNK(st.st_mode):
        v = 'L'
    elif stat.S_ISDIR(st.st_mode):
        v = 'D'
    else:
        n += 1
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:10]
        mode = oct(st.st_mode & 0o777) if osn == 'Linux' else '-'
        mt = 'old' if st.st_mtime < 1.1e9 else 'new'
        v = f'F:{st.st_size}:{h}:{mode}:{mt}'
    print(f'DIFF::m.{case}.{esc(rel)}={v}')
print(f'DIFF::m.{case}._n={n}')
