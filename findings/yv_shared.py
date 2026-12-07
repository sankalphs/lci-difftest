#!/usr/bin/env python3
"""Run lci (shared or with extra args) in existing YV work clones; print DIFF markers, gaps and skips.
Usage: yv_shared.py <work dir> [lci args...]"""
import glob, json, os, subprocess, sys

work = sys.argv[1]
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')
p = subprocess.run(['lci', 'run', '--json', '--no-cache'] + sys.argv[2:], cwd=work, capture_output=True, text=True,
                   encoding='utf-8', errors='replace', env=env)
e = json.loads(p.stdout)
r = e.get('result') or {}
ld = r.get('log_dir')
rj = json.load(open(os.path.join(ld, 'result.json'), encoding='utf-8'))
print('ok', r.get('ok'), 'exit', p.returncode)
print('skipped', json.dumps(rj.get('skipped'), ensure_ascii=True)[:400])
print('gaps', json.dumps(rj.get('gaps'), ensure_ascii=True)[:400])
for s in rj.get('shimmed') or []:
    print('notes', s.get('job'), s.get('leg'), json.dumps(s.get('notes'), ensure_ascii=True)[:400])
for f in sorted(glob.glob(os.path.join(ld, '**', '*.log'), recursive=True)):
    for line in open(f, encoding='utf-8', errors='replace'):
        if 'DIFF::' in line or 'checkout:' in line:
            print(os.path.basename(f), line.rstrip()[:200].encode('ascii', 'backslashreplace').decode())
