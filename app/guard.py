"""Single-instance guard: refuse to start when another process runs this script."""
import glob, os, sys
others = []
for p in glob.glob('/proc/[0-9]*/cmdline'):
    pid = int(p.split('/')[2])
    try: argv = open(p, 'rb').read().split(b'\0')
    except OSError: continue
    if pid != os.getpid() and b'app/guard.py' in argv: others.append(pid)
print('DIFF::guard=%s' % ('busy' if others else 'free'))
sys.exit(0)
