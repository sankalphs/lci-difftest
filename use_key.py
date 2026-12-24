# refuses a key that others can read, as ssh does
import os, sys
m = os.stat(sys.argv[1]).st_mode & 0o777
if m & 0o077: sys.exit("Permissions %04o for %s are too open." % (m, sys.argv[1]))
print("ok")
