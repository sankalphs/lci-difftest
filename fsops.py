"""python fsops.py rm <path>...  remove trees (links not followed, read-only ok, long paths ok)
python fsops.py cat <path>...   print DIFF::cat.<n>=<content or MISSING>"""
import os, shutil, stat, sys

WIN = os.name == 'nt'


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



def isjunction(p):
    try:
        return getattr(os.lstat(p), 'st_reparse_tag', 0) == 0xA0000003
    except OSError:
        return False


def rm(p):
    p = X(p)
    if not os.path.lexists(p):
        return
    if os.path.islink(p) or isjunction(p):
        try:
            os.unlink(p)
        except OSError:
            os.rmdir(p)
        return
    if os.path.isdir(p):
        for d, dirs, files in os.walk(p):
            os.chmod(d, 0o755)
            keep = []
            for n in dirs:
                q = os.path.join(d, n)
                if os.path.islink(q) or isjunction(q):
                    continue
                os.chmod(q, 0o755)
                keep.append(n)
            dirs[:] = keep
            for n in files:
                q = os.path.join(d, n)
                if not os.path.islink(q):
                    os.chmod(q, 0o644)

        def onerr(fn, path, _):
            if isjunction(path):
                os.rmdir(path)
            else:
                os.chmod(path, 0o644)
                fn(path)
        shutil.rmtree(p, onerror=onerr)
    else:
        os.chmod(p, 0o644)
        os.unlink(p)


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'rm':
        for a in args:
            rm(a)
    elif cmd == 'cat':
        for a in args:
            k = ''.join(c if c.isalnum() else '_' for c in a)
            try:
                v = open(X(a), 'rb').read().decode('utf-8', 'replace').strip().replace('\n', '\\n')
            except OSError as e:
                v = 'MISSING' if not os.path.lexists(X(a)) else 'ERR%d' % e.errno
            print('DIFF::cat.%s=%s' % (k, v), flush=True)
