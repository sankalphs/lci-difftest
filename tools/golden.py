import sys

got = ('alpha\n' + 'beta\n').encode()
want = open('golden/expected.txt', 'rb').read()
print('DIFF::golden.want=' + want.hex())
if got != want:
    print('golden mismatch: got %r want %r' % (got, want))
    sys.exit(1)
print('DIFF::golden=ok')
