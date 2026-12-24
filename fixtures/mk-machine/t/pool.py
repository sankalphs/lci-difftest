# planted bug: a task waits for a task of the same pool; with one worker it never ends
import os, sys, faulthandler
from concurrent.futures import ThreadPoolExecutor
faulthandler.dump_traceback_later(10, exit=True)
n = len(os.sched_getaffinity(0)); print("DIFF::cpus=%d" % n, flush=True)
with ThreadPoolExecutor(n) as p:
    print(p.submit(lambda: p.submit(lambda: "DIFF::pool=done").result()).result())
