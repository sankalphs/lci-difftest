"""Make the upload test tree."""
import os

def w(p, s, mode=None):
    os.makedirs(os.path.dirname(p) or '.', exist_ok=True)
    with open(p, 'wb') as f:
        f.write(s.encode())
    if mode and os.name != 'nt':
        os.chmod(p, mode)

w('t/s1/a.txt', 'alpha\n')
w('t/s2/b.txt', 'bravo\r\n')
w('t/.hs/x.txt', 'hidden-mid\n')
w('.hdir/f.txt', 'hidden-dir-file\n')
w('.hdir/g.txt', 'hidden-dir-file2\n')
w('site/index.html', '<h1>hi</h1>\n')
w('site/.env', 'DEPLOY_TARGET=prod\n')
w('bin/run.sh', '#!/bin/sh\necho ran\n', 0o755)
if os.name != 'nt':
    w('cc/Case.txt', 'upper\n')
    w('cc/case.txt', 'lower\n')
else:
    w('cc/Case.txt', 'upper\n')
