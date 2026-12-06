import hashlib, os, sys

root = sys.argv[1]

def put(rel, b):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'wb') as f:
        f.write(b)

# 30 MiB of incompressible data plus 1 MiB of zeros
put('big/blob.bin', hashlib.shake_256(b'za-big').digest(30 << 20))
put('big/zeros.bin', bytes(1 << 20))
for a in range(6):
    for b in range(50):
        put('small/d%d/f%03d.txt' % (a, b), ('%d/%d\n' % (a, b)).encode() * (b + 1))
put('small/empty.txt', b'')
put('small/crlf.txt', b'a\r\nb\r\n')
put('small/sp ace ü.txt', b'unicode name\n')
put('one.txt', b'one\n')
