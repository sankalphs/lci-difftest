"""Run man.py for each subdirectory of a directory: case = prefix + subdir name without the OS suffix."""
import os
import subprocess
import sys

pre, d = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
if not os.path.isdir(d):
    print(f"DIFF::m.{pre}=NONE")
    sys.exit(0)
for x in sorted(os.listdir(d)):
    case = pre + x.replace('-Linux', '').replace('-Windows', '')
    subprocess.run([sys.executable, os.path.join(here, 'man.py'), case, os.path.join(d, x)], check=True)
