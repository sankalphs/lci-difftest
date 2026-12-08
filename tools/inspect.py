"""Print the work tree as later steps see it, as DIFF:: markers (ASCII only)."""
import hashlib, os, re, subprocess, sys

ROOTS = sys.argv[1:] or ['.']


def key(p):
    k = re.sub(r'[^A-Za-z0-9_.\-]', '_', p)
    if not p.isascii() or len(k) > 80:
        k = 'h' + hashlib.sha1(p.encode('utf-8')).hexdigest()[:10]
    return k


def git(*a):
    r = subprocess.run(['git', *a], capture_output=True)
    return r.stdout.decode('utf-8', 'replace')


def info(p):
    if os.path.islink(p):
        t = os.readlink(p).replace('\\', '/')
        return 'link:' + t + ',exists:' + str(int(os.path.exists(p)))
    if os.path.isdir(p):
        return 'dir'
    if not os.path.exists(p):
        return 'missing'
    b = open(p, 'rb').read()
    crlf = b.count(b'\r\n')
    return 'size:%d,crlf:%d,cr:%d,lf:%d,last:%s,bom:%s,sha:%s' % (
        len(b), crlf, b.count(b'\r') - crlf, b.count(b'\n') - crlf, b[-1:].hex() or '-',
        b[:2].hex() if b[:2] in (b'\xff\xfe', b'\xfe\xff') else '-', hashlib.sha1(b).hexdigest()[:8])


files = [f for f in git('ls-files', '-z', '--', *ROOTS).split('\0') if f]
for f in files:
    if f.startswith('.github/'):
        continue
    print('DIFF::f.' + key(f) + '=' + info(f))
    if os.name != 'nt' and os.path.isfile(f) and not os.path.islink(f):
        print('DIFF::x.' + key(f) + '=' + str(int(os.access(f, os.X_OK))))
for line in git('ls-files', '--eol', '--', *ROOTS).splitlines():
    # i/lf    w/crlf  attr/text eol=lf      path
    m = re.match(r'(\S+)\s+(\S+)\s+attr/(.*?)\s*\t(.*)$', line)
    if m and not m.group(4).startswith('.github/'):
        print('DIFF::eol.' + key(m.group(4)) + '=' + m.group(1) + ' ' + m.group(2) + ' ' + (m.group(3) or '-'))
st = sorted(l for l in git('status', '--porcelain', '--untracked-files=all').splitlines())
print('DIFF::status=' + (';'.join(st) if st else 'clean'))
ds = git('diff', '--stat').strip().splitlines()
print('DIFF::diffstat=' + (ds[-1].strip() if ds else 'none'))
print('DIFF::diffcheck=' + str(subprocess.run(['git', 'diff', '--quiet']).returncode))
