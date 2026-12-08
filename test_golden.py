import sys
want = open('want.txt', 'rb').read()
print('DIFF::cr=%d' % want.count(b'\r'))
sys.exit(0 if want == b'alpha\nbeta\n' else 1)
