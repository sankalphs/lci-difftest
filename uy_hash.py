import hashlib, sys
for name in sys.argv[1:]:
    b = open(name, 'rb').read()
    cr = b.count(b'\r')
    b = b.replace(b'\r\n', b'\n').rstrip(b'\n')
    parts = [hashlib.sha256(b[i * len(b) // 8:(i + 1) * len(b) // 8]).hexdigest()[:6] for i in range(8)]
    print('DIFF::%s=%d %s cr=%s parts=%s' % (name.split('/')[-1].split('\\')[-1], len(b),
          hashlib.sha256(b).hexdigest()[:16], 'yes' if cr else 'no', '.'.join(parts)))
