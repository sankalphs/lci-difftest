#!/usr/bin/env python3
"""State of the whole machine, for a run inside the lo-dev container (as root).

snap.py take OUT          files (type, mode, owner, size, times, link, sha256 of small ones), processes, open ports, crontabs
snap.py diff A B          prints the differences as JSON lines {path, what, detail}
"""
import hashlib, json, os, pickle, stat, subprocess, sys

SKIP = {'/proc', '/sys', '/dev', '/lo'}
HASH = ('/home/', '/etc/', '/root/', '/usr/local/', '/opt/', '/var/spool/', '/tmp/', '/usr/bin/', '/usr/share/dotnet', '/srv/')


def files():
    out = {}
    st = ['/']
    while st:
        d = st.pop()
        try:
            es = list(os.scandir(d))
        except OSError:
            continue
        for e in es:
            p = e.path
            if p in SKIP:
                continue
            try:
                s = e.stat(follow_symlinks=False)
            except OSError:
                continue
            m, h = s.st_mode, None
            if stat.S_ISDIR(m):
                t = 'd'
                st.append(p)
            elif stat.S_ISLNK(m):
                t, h = 'l', os.readlink(p)
            elif stat.S_ISREG(m):
                t = 'f'
                if s.st_size < 3_000_000 and p.startswith(HASH) and '/toolcache/' not in p:
                    try:
                        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
                    except OSError:
                        pass
            else:
                t = 'x'
            out[p] = (t, stat.S_IMODE(m), s.st_uid, s.st_gid, s.st_size if t != 'd' else 0, s.st_mtime_ns, h)
    return out


def procs():
    out = {}
    for p in os.listdir('/proc'):
        if p.isdigit() and int(p) != os.getpid():
            try:
                c = open(f'/proc/{p}/cmdline', 'rb').read().replace(b'\0', b' ').decode('utf-8', 'replace').strip()
                u = os.stat(f'/proc/{p}').st_uid
            except OSError:
                continue
            if c and 'snap.py' not in c:
                out[p] = f'uid={u} {c[:200]}'
    return out


def ports():
    # The container shares the network of the host: only sockets of processes of this container count.
    r = subprocess.run(['ss', '-H', '-lntup'], capture_output=True, text=True).stdout
    return sorted({' '.join(l.split()[i] for i in (0, 4)) for l in r.splitlines() if 'users:' in l})


def take(o):
    pickle.dump({'files': files(), 'procs': procs(), 'ports': ports()}, open(o, 'wb'))


def diff(a, b):
    A, B = (pickle.load(open(x, 'rb')) for x in (a, b))
    fa, fb = A['files'], B['files']
    out = []
    for p in sorted(set(fa) | set(fb)):
        x, y = fa.get(p), fb.get(p)
        if x == y:
            continue
        if x is None:
            out.append((p, 'new', f'{y[0]} {y[1]:o} {y[2]}:{y[3]} {y[4]}'))
        elif y is None:
            out.append((p, 'gone', x[0]))
        else:
            w = []
            if x[0] != y[0]:
                w.append(f'type {x[0]}>{y[0]}')
            if x[6] != y[6] or x[4] != y[4] or (x[0] == 'f' and x[6] is None and x[5] != y[5]):
                w.append('content')
            if x[1] != y[1]:
                w.append(f'mode {x[1]:o}>{y[1]:o}')
            if x[2:4] != y[2:4]:
                w.append(f'owner {x[2]}:{x[3]}>{y[2]}:{y[3]}')
            if not w:
                if x[0] == 'd':
                    continue
                w.append('mtime')
            out.append((p, 'changed', ', '.join(w)))
    for k in ('procs', 'ports'):
        x, y = A[k], B[k]
        x, y = (set(v.items()) if isinstance(v, dict) else set(v) for v in (x, y))
        out += [(k, 'gone', str(i)) for i in sorted(x - y)] + [(k, 'new', str(i)) for i in sorted(y - x)]
    for r in out:
        print(json.dumps(r))


{'take': take, 'diff': diff}[sys.argv[1]](*sys.argv[2:])
