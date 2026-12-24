# the rule of lintian: files 0644 or 0755, folders 0755
import subprocess, sys
bad = 0
for l in subprocess.run(['dpkg-deb', '-c', sys.argv[1]], capture_output=True, text=True, check=True).stdout.splitlines():
    mode, name = l.split()[0], l.split()[-1]
    if mode not in ('-rw-r--r--', '-rwxr-xr-x', 'drwxr-xr-x'):
        print('non-standard-perm', mode, name); bad = 1
sys.exit(bad)
