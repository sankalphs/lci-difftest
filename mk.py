import os, random, sys
LINUX = sys.platform.startswith('linux')
OLD = 978307200  # 2001-01-01
def w(p, data):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, 'wb') as f:
        f.write(data if isinstance(data, bytes) else data.encode())
def txt(p, n=3):
    w(p, ''.join(f'{p} line {i}\n' for i in range(n)))
for p in ['t/a.txt', 't/b.log', 't/k.txt', 't/x1.txt', 't/x[1].txt', 't/a[b.txt', 't/sp ace.txt',
          't/ünï.txt', 't/dir.txt/inner.txt', 't/sub/c.txt', 't/sub/c.log', 't/sub/deep/d.txt',
          't/sub/.inner.txt', 't/.hid/h.txt', 't/.dot.txt', 't2/e.txt', 't2/sub/f.txt', 't/A2.TXT']:
    txt(p)
w('t/zero.txt', b'')
w('t/crlf.txt', b'one\r\ntwo\r\nlone\rcr\n')
w('t/bin.dat', bytes(range(256)) * 4)
w('t/exec.sh', '#!/bin/sh\necho hi\n')
os.chmod('t/exec.sh', 0o755)
txt('t/old.txt')
os.utime('t/old.txt', (OLD, OLD))
os.makedirs('t/empty', exist_ok=True)
os.makedirs('t/sub/emptysub', exist_ok=True)
if LINUX:
    for p in ['tw/bs\\name.txt', 'tw/tab\tname.txt', 'tw/trail.', 'tw/ lead.txt', 'tw/sp\\ ace.txt', 'tw/ok.txt']:
        txt(p)
    for p in ['tl/a.txt', 'tl/sub/c.txt']:
        txt(p)
    os.symlink('a.txt', 'tl/lnk')
    os.symlink('sub', 'tl/lnkdir')
    os.symlink('nowhere', 'tl/broken')
if 'big' in sys.argv:
    rnd = random.Random(7)
    block = bytearray(rnd.randbytes(1 << 20))
    os.makedirs('big', exist_ok=True)
    with open('big/big.bin', 'wb') as f:
        for i in range(50):
            block[:4] = i.to_bytes(4, 'little')
            f.write(block)
print('mk done')
