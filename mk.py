"""Make test trees with fixed bytes, modes and times.

python mk.py main <dir>        portable tree
python mk.py extra <dir>       OS links: Linux symlinks, Windows junctions
python mk.py long <dir>        a path longer than 260 chars
python mk.py trail <dir>       names with a trailing dot / space
python mk.py ent <case> <dir>  cache entry of an over-case
python mk.py pre <case> <dir>  pre-state of an over-case (before the restore)
"""
import os, random, sys, unicodedata

WIN = os.name == 'nt'
T_FILE = 1600000000_123456789
T_DIR = 1600000100_500000000
T_LINK = 1600000200_250000000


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



def wf(p, data, mode=None):
    if isinstance(data, str):
        data = data.encode()
    os.makedirs(X(os.path.dirname(p) or '.'), exist_ok=True)
    with open(X(p), 'wb') as f:
        f.write(data)
    os.utime(X(p), ns=(T_FILE, T_FILE))
    if mode is not None:
        os.chmod(X(p), mode)


def md(p, mode=None):
    os.makedirs(X(p), exist_ok=True)
    if mode is not None:
        os.chmod(X(p), mode)


def link(target, p):
    os.symlink(target, p)
    os.utime(p, ns=(T_LINK, T_LINK), follow_symlinks=False)


def junction(target, p):
    import _winapi
    _winapi.CreateJunction(os.path.abspath(target), os.path.abspath(p))


def dirtimes(root):
    # deepest first, so a parent keeps its time; links and junctions are not entered
    def rec(p):
        for e in os.scandir(p):
            q = os.path.join(p, e.name)
            if e.is_dir(follow_symlinks=False) and not e.is_symlink() and not _isjunction(q):
                rec(q)
                os.utime(q, ns=(T_DIR, T_DIR))
    rec(X(root))


def _isjunction(p):
    try:
        return getattr(os.lstat(p), 'st_reparse_tag', 0) == 0xA0000003
    except OSError:
        return False


def main(d):
    wf(f'{d}/plain.txt', 'hello\n')
    wf(f'{d}/empty.txt', '')
    md(f'{d}/emptydir')
    wf(f'{d}/nested/a/b/deep.txt', 'deep\n')
    md(f'{d}/nested/emptysub')
    for n in ['sp ace.txt', 'hash#1.txt', 'pct%41.txt', 'br[a]c.txt', "q'uote.txt", 'plus+amp&.txt',
              'semi;eq=.txt', '~tilde.txt', 'lead -dash.txt', '{brace}.txt', '!bang.txt']:
        wf(f'{d}/names/{n}', n + '\n')
    wf(f'{d}/names/' + unicodedata.normalize('NFC', 'café-nfc.txt'), 'nfc\n')
    wf(f'{d}/names/' + unicodedata.normalize('NFD', 'café-nfd.txt'), 'nfd\n')
    wf(f'{d}/names/dir é/x.txt', 'x\n')
    wf(f'{d}/names/漢字/\U0001f642.txt', 'emoji\n')
    wf(f'{d}/.hid.txt', 'hidden\n')
    wf(f'{d}/.hdir/h.txt', 'hdir\n')
    wf(f'{d}/gitdir/.git/HEAD', 'ref: refs/heads/main\n')
    wf(f'{d}/gitdir/.git/config', '[core]\n\tbare = false\n')
    wf(f'{d}/gitdir/.git/objects/ab/cdef', 'obj\n')
    wf(f'{d}/gitdir/.gitignore', '*.txt\n')
    wf(f'{d}/gitdir/a.txt', 'a\n')
    wf(f'{d}/gitdir/sub/.git', 'gitdir: ../.git/modules/sub\n')
    wf(f'{d}/crlf.txt', b'a\r\nb\r\nlone\rcr')
    wf(f'{d}/bin.dat', bytes(range(256)) * 4)
    for i in range(2000):
        wf(f'{d}/many/f{i:04d}.txt', f'{i}\n')
    if not os.environ.get('VF_NOBIG'):
        wf(f'{d}/big.bin', random.Random(7).randbytes(50 * 1024 * 1024))
    for n, m in [('m664.txt', 0o664), ('m777.sh', 0o777), ('m600.txt', 0o600), ('m444.txt', 0o444),
                 ('m755.sh', 0o755), ('m640.txt', 0o640), ('m666.txt', 0o666), ('m700.sh', 0o700)]:
        wf(f'{d}/modes/{n}', n + '\n', m)
    wf(f'{d}/modes/d775/f.txt', 'f\n')
    wf(f'{d}/modes/d777/f.txt', 'f\n')
    dirtimes(d)
    md(f'{d}/modes/d775', 0o775)
    md(f'{d}/modes/d777', 0o777)


def extra(d):
    wf(f'{d}/t.txt', 'target\n')
    wf(f'{d}/sub/s.txt', 'sub\n')
    if WIN:
        os.makedirs('vf_out', exist_ok=True)
        wf('vf_out/o.txt', 'out\n')
        junction(f'{d}/sub', f'{d}/jn_dir')
        junction('vf_out', f'{d}/jn_out')
        os.makedirs('vf_gone', exist_ok=True)
        junction('vf_gone', f'{d}/jn_broken')
        os.rmdir('vf_gone')
    else:
        wf('vf_out/o.txt', 'out\n')
        link('t.txt', f'{d}/ln_file')
        link('sub', f'{d}/ln_dir')
        link('../vf_out/o.txt', f'{d}/ln_up')
        link('../vf_out', f'{d}/ln_updir')
        link('/etc/hostname', f'{d}/ln_abs')
        link('nope.txt', f'{d}/ln_broken')
    dirtimes(d)


def cyc(d):
    wf(f'{d}/t.txt', 'target' + chr(10))
    wf(f'{d}/sub/s.txt', 'sub' + chr(10))
    if WIN:
        junction(d, f'{d}/jn_loop')
        junction(d, f'{d}/sub/jn_parent')
    else:
        link('.', f'{d}/ln_loop')
        link('ln_self', f'{d}/ln_self')
        link('..', f'{d}/sub/ln_parent')
    dirtimes(d)


def long(d):
    p = f'{d}/' + 'd' * 100 + '/' + 'e' * 100 + '/' + 'f' * 80 + '.txt'
    wf(p, 'long\n')
    dirtimes(d)


def trail(d):
    wf(f'{d}/dot.', 'dot\n')
    wf(f'{d}/sp ', 'sp\n')
    wf(f'{d}/dir./in.txt', 'in\n')
    dirtimes(d)


def ent(case, d):
    if case == 'ov':
        wf(f'{d}/t', 'new'+chr(10))
    if case == 'ow':
        wf(f'{d}/t/f', 'new'+chr(10))
    if case in ('o1', 'o2', 'o3', 'o6'):
        wf(f'{d}/t', 'new\n')
    elif case in ('o4', 'o9'):
        wf(f'{d}/tt', 'tt\n')
        link('tt', f'{d}/t')
    elif case in ('o5', 'o11'):
        wf(f'{d}/t/f', 'new\n')
    dirtimes(d)


def pre(case, d):
    if case == 'o5w':
        wf('vf_victim5/v.txt', 'victim'+chr(10))
        md(d)
        junction('vf_victim5', f'{d}/t')
        return
    if case in ('o1', 'o4'):
        wf(f'{d}/t/keep.txt', 'keep\n')
    elif case == 'o2':
        md(f'{d}/t')
    elif case == 'o3':
        wf('vf_victim3.txt', 'victim\n')
        md(d)
        os.symlink('../vf_victim3.txt', f'{d}/t')
    elif case == 'o5':
        wf('vf_victim5/v.txt', 'victim\n')
        md(d)
        os.symlink('../vf_victim5', f'{d}/t')
    elif case == 'o6':
        wf(f'{d}/t', 'old\n', 0o444)
    elif case == 'o9':
        wf(f'{d}/t', 'old\n')
    elif case == 'o11':
        wf('vf_victim11/v.txt', 'victim\n')
        md(d)
        junction('vf_victim11', f'{d}/t')


if __name__ == '__main__':
    a = sys.argv[1:]
    {'main': main, 'extra': extra, 'cyc': cyc, 'long': long, 'trail': trail}[a[0]](a[1]) if a[0] not in ('ent', 'pre') \
        else {'ent': ent, 'pre': pre}[a[0]](a[1], a[2])
