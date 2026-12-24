"""MN: run a fixture in lci by hand and print the rows.   MNS=<work dir> python3 findings/mn_try.py <fixture> [-r] [lci flags]     (-r: the text answer)"""
import json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mn_meta as M
a = sys.argv[1:]
w = M.make(a[0], 'BASE')
if '-r' in a:
    a.remove('-r')
    p = subprocess.run([M.LCI, 'run', '--no-cache', *a[1:]], cwd=w, env=M.env(), capture_output=True, text=True, timeout=110)
    print(p.returncode, p.stdout[-3500:], p.stderr[:1800])
else:
    t, g = M.table(M.lci(w, *(['--no-cache'] + a[1:]), limit=110))
    for k, v in t.items():
        print(k, v['name'], v['c'], v['why'], v['err'], v['steps'], v['m'], v['out'] or '', v['ann'] or '')
    print(g)
