"""Run a script unless another process already runs this guard."""
import os, runpy, subprocess, sys

pids = subprocess.run(["pgrep", "-f", "ci/once.py"], capture_output=True, text=True).stdout.split()
others = [p for p in pids if int(p) != os.getpid()]
if others:
    print("DIFF::guard=busy")
    sys.exit("another deploy is running")
print("DIFF::guard=free")
runpy.run_path(sys.argv[1], run_name="__main__")
