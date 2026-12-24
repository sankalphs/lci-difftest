#!/usr/bin/env python3
"""mw_seq.py <cases.py> [name,...]  repair loops: SEQ = {name: [(files or None, [lci args], ...), ...]}; each step writes files, commits, runs the lci commands, prints the short answer."""
import json, os, runpy, shutil, subprocess, sys, tempfile
import mw_run as M, mw_try as T


def main(path, only=None):
    for name, steps in runpy.run_path(path)['SEQ'].items():
        if only and name not in only.split(','): continue
        e = M.env(); w = tempfile.mkdtemp(prefix='s', dir=M.MW + '/work') + '/lci-difftest'; os.makedirs(w); print('########', name)
        g = lambda *a: subprocess.run(['git', '-C', w] + list(a), check=True, env=e, capture_output=True)
        g('init', '-q', '-b', 'main')
        for n, (files, *cmds) in enumerate(steps):
            for k, v in (files or {}).items():
                if v is None: os.remove(f'{w}/{k}'); continue
                os.makedirs(os.path.dirname(f'{w}/{k}') or w, exist_ok=True); open(f'{w}/{k}', 'wb').write(v if isinstance(v, bytes) else v.encode())
                if k.endswith('.sh'): os.chmod(f'{w}/{k}', 0o755)
            if files: g('add', '-A'); g('commit', '-qm', f'{name} {n}')
            for c in cmds:
                p = M.run(w, e, c, '170')
                try: d = json.loads(p.stdout)
                except ValueError: d = p.stdout + p.stderr
                if isinstance(d, dict) and 'jobs' in (d.get('result') or {}) or isinstance(d, str) or d.get('error'): T.show(f'{n} lci ' + ' '.join(c), d, p)
                else: print(f'===== {n} lci', ' '.join(c), 'exit', p.returncode, json.dumps(d.get('result'))[:1500])
        if not os.environ.get('KEEP'): shutil.rmtree(os.path.dirname(w), ignore_errors=True)
        else: print('KEPT', w)


if __name__ == '__main__': main(*sys.argv[1:])
