"""Emit masked values around lci's 64 KiB flush point. Prints only tags, lengths and DIFF markers.

Usage: python uy_emit.py cut|long|ml|many
The scanner (findings/uy_scan.py) imports secrets() to look for raw values in the logs.
"""
import hashlib
import sys
import time

S1 = 'uyStrad9f3k2Lq8ZpW1xYv7'
ML = ('uyMLa1b2c3q', 'uyMLd4e5f6r')
OFFS = [65500, 65520, 65525, 65530, 65533, 65534, 65535, 65536, 65537, 65540, 131060, 131070]


def long_secret(n=70000):
    s = ''.join(hashlib.sha256(('uyL%d' % i).encode()).hexdigest() for i in range(n // 64 + 2))
    return 'L' + s[:n - 1]


def many(n=3000):
    return ['uyM%04d%s' % (i, hashlib.sha256(('m%d' % i).encode()).hexdigest()[:10]) for i in range(n)]


def secrets():
    return {'S1': S1, 'L': long_secret(), 'ML1': ML[0], 'ML2': ML[1], 'M0': many()[0], 'M2999': many()[2999]}


def w(stream, b, flush=True):
    stream.write(b)
    if flush:
        stream.flush()


def line(tag, off, secret):
    head = (tag + ':').encode()
    return head + b'q' * (off - len(head)) + secret.encode() + b'TAIL\n'


def main():
    out, err = sys.stdout.buffer, sys.stderr.buffer
    case = sys.argv[1]
    if case == 'cut':
        w(out, ('::add-mask::%s\n' % S1).encode())
        time.sleep(0.5)
        w(out, ('UYALONE:%s\n' % S1).encode())
        for off in OFFS:
            w(out, line('UYO%d' % off, off, S1))
        for off in OFFS:
            w(err, line('UYE%d' % off, off, S1))
        time.sleep(0.5)
        # The secret split over two writes, at and around the 64 KiB point.
        for off in (65530, 65536):
            b = line('UYS%d' % off, off, S1)
            for cut in (off - 1, off + 5, off + 11):
                w(out, b[:cut])
                time.sleep(0.3)
                w(out, b[cut:])
        w(out, ('DIFF::alone=%s\n' % S1).encode())
    elif case == 'long':
        L = long_secret()
        w(out, ('::add-mask::%s\n' % L).encode())
        time.sleep(0.5)
        w(out, ('UYL1:%sEND\n' % L).encode())
        w(out, b'UYL2:' + b'q' * 65000 + L.encode() + b'END\n')
        w(out, b'UYL3:' + b'q' * 70000 + L.encode() + b'q' * 1000 + b'END\n')
        w(err, b'UYL4:' + b'q' * 65530 + L.encode() + b'END\n')
        print('DIFF::long_len=%d' % len(L), flush=True)
    elif case == 'ml':
        w(out, ('::add-mask::%s%%0A%s\n' % ML).encode())
        time.sleep(0.5)
        w(out, ('UYML1:%s\n' % ML[1]).encode())
        w(out, b'UYML2:' + b'q' * 65530 + ML[1].encode() + b'TAIL\n')
        w(out, b'UYML3:' + b'q' * 65530 + ML[0].encode() + b'TAIL\n')
        w(out, ('DIFF::ml1=%s\n' % ML[0]).encode())
        w(out, ('DIFF::ml2=%s\n' % ML[1]).encode())
    elif case == 'many':
        m = many()
        for v in m:
            out.write(('::add-mask::%s\n' % v).encode())
        out.flush()
        time.sleep(1)
        t0 = time.time()
        for j in range(20000):
            out.write(('UYM%d: %s x %s y %s\n' % (j, m[j % 3000], m[(j * 7) % 3000], 'z' * 40)).encode())
        out.flush()
        print('UYTIME many_write=%.1f' % (time.time() - t0), flush=True)
        print('DIFF::many_last=%s' % m[2999], flush=True)
    else:
        raise SystemExit('unknown case')


if __name__ == '__main__':
    main()
