"""Print a manifest: python man.py <label> <root>...

One line per path: DIFF::m.<label>.<id>=<escaped path>|<type and attributes>.
A directory named "many" is one line (count + digest).
"""
import hashlib, os, stat, sys

WIN = os.name == 'nt'
RO, HID, SYS = 0x1, 0x2, 0x4


SEP = chr(92)
PFX = SEP * 2 + '?' + SEP


def X(p):
    if not WIN:
        return os.path.abspath(p)
    if p.startswith(PFX):
        return p
    p = p.replace('/', SEP)
    if not (len(p) > 1 and p[1] == ':'):
        p = os.getcwd() + SEP + p
    return PFX + p



def esc(s):
    return s.replace(os.sep, '/').encode('unicode_escape').decode('ascii').replace('|', '\\x7c')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()[:12]


def T(ns):
    return ns if ns < 1700000000 * 10**9 else 'now'


def attrs(p):
    st = os.lstat(p)
    tag = getattr(st, 'st_reparse_tag', 0)
    wa = ''
    if WIN:
        wa = ' a=%x' % (getattr(st, 'st_file_attributes', 0) & (RO | HID | SYS))
    if tag == 0xA0000003:
        try:
            t = os.readlink(p)
        except OSError as e:
            t = 'ERR' + str(e.errno)
        t = t.replace('\\\\?\\', '').replace('\\??\\', '')
        return 'J ->' + esc(os.path.basename(t.rstrip('\\'))) + ' ok=%d' % os.path.exists(p)
    if stat.S_ISLNK(st.st_mode):
        return 'L ->' + esc(os.readlink(p)) + ' t=%s' % T(st.st_mtime_ns)
    if stat.S_ISDIR(st.st_mode):
        return 'D m=%o t=%s%s' % (stat.S_IMODE(st.st_mode), T(st.st_mtime_ns), wa)
    if stat.S_ISREG(st.st_mode):
        return 'F s=%d h=%s m=%o n=%d t=%s%s' % (st.st_size, sha(p), stat.S_IMODE(st.st_mode), st.st_nlink,
                                                T(st.st_mtime_ns), wa)
    return 'O m=%o' % st.st_mode


def emit(label, rel, val):
    rel = rel.replace(os.sep, '/')
    k = hashlib.sha1(rel.encode('utf-8', 'surrogateescape')).hexdigest()[:10]
    print('DIFF::m.%s.%s=%s|%s' % (label, k, esc(rel), val), flush=True)


def many(label, rel, p):
    h = hashlib.sha256()
    n = 0
    for name in sorted(os.listdir(p)):
        q = os.path.join(p, name)
        h.update(('%s|%s\n' % (name, attrs(q))).encode())
        n += 1
    emit(label, rel, 'MANY n=%d h=%s' % (n, h.hexdigest()[:12]))


def walk(label, root):
    base = X(root)
    if not os.path.lexists(base):
        emit(label, root, 'MISSING')
        return
    if not os.path.isdir(base) or os.path.islink(base):
        emit(label, root, attrs(base))
        return
    out = []
    for d, dirs, files in os.walk(base):
        keep = []
        for n in sorted(dirs):
            q = os.path.join(d, n)
            rel = root + '/' + q[len(base) + 1:]
            if n == 'many':
                many(label, rel, q)
            elif os.path.islink(q) or attrs(q).startswith('J'):
                out.append((rel, attrs(q)))
            else:
                out.append((rel, attrs(q)))
                keep.append(n)
        dirs[:] = keep
        for n in sorted(files):
            q = os.path.join(d, n)
            out.append((root + '/' + q[len(base) + 1:], attrs(q)))
    for rel, v in sorted(out):
        emit(label, rel, v)


if __name__ == '__main__':
    label = sys.argv[1]
    for r in sys.argv[2:]:
        walk(label, r)
