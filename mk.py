"""python mk.py jn | trail | show-jn | show-trail <dir> | rm <dir>... (Windows)"""
import os, shutil, sys

SEP = chr(92)


def X(p):
    return SEP * 2 + '?' + SEP + os.getcwd() + SEP + p.replace('/', SEP)


cmd, args = sys.argv[1], sys.argv[2:]
if cmd == 'jn':  # out/sub/s.txt and the junction out/jn -> out/sub
    import _winapi
    os.makedirs('jo/sub')
    open('jo/sub/s.txt', 'w').write('s\n')
    _winapi.CreateJunction(os.path.abspath('jo/sub'), os.path.abspath('jo/jn'))
elif cmd == 'trail':  # names that end in a dot or a space
    os.makedirs(X('tr/dir.'))
    for n in ['tr/dot.', 'tr/sp ', 'tr/dir./in.txt', 'tr/plain.txt']:
        open(X(n), 'w').write('x\n')
elif cmd == 'show-jn':
    d = args[0]
    out = []
    for n in sorted(os.listdir(d)):
        st = os.lstat(os.path.join(d, n))
        tag = getattr(st, 'st_reparse_tag', 0)
        kind = {0: 'dir' if os.path.isdir(os.path.join(d, n)) else 'file', 0xA0000003: 'junction',
                0xA000000C: 'symlink'}.get(tag, hex(tag))
        ok = os.path.exists(os.path.join(d, n, 's.txt')) if kind != 'file' else ''
        out.append(f'{n}:{kind}:{ok}')
    print('DIFF::' + d + '=' + ' '.join(out))
elif cmd == 'show-trail':
    d = args[0]
    names = []
    for r, ds, fs in os.walk(X(d)):
        for n in ds + fs:
            names.append(repr((os.path.join(r, n))[len(X(d)) + 1:].replace(SEP, '/')))
    print('DIFF::' + d + '=' + ' '.join(sorted(names)) if names else 'DIFF::' + d + '=none')
elif cmd == 'rm':
    for a in args:
        p = X(a)
        if os.path.lexists(p):
            for r, ds, fs in os.walk(p):
                ds[:] = [n for n in ds if getattr(os.lstat(os.path.join(r, n)), 'st_reparse_tag', 0) == 0]
            shutil.rmtree(p, ignore_errors=True)
            if os.path.lexists(p):
                print('left', a)
