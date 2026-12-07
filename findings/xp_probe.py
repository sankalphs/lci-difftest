#!/usr/bin/env python3
"""XP: ask lci plan which single input declarations it accepts.

Usage: python findings/xp_probe.py <workdir>   (prints one line per declaration: ok / refusal)
"""
import json, os, subprocess, sys

DECLS = sys.argv[2:] or []


def probe(work, decl):
    wf = os.path.join(work, '.github', 'workflows')
    os.makedirs(wf, exist_ok=True)
    for f in os.listdir(wf):
        os.remove(os.path.join(wf, f))
    open(os.path.join(wf, 'p.yml'), 'w', encoding='utf-8', newline='\n').write(
        "on:\n  push:\n  workflow_dispatch:\n    inputs:\n      " + decl + "\njobs:\n  a:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo\n")
    subprocess.run(['git', 'add', '-A'], cwd=work, capture_output=True)
    subprocess.run(['git', 'commit', '-qm', 'p', '--allow-empty'], cwd=work, capture_output=True)
    p = subprocess.run(['lci', 'plan', '--json'], cwd=work, capture_output=True, text=True)
    try:
        d = json.loads(p.stdout)
    except ValueError:
        return 'noparse ' + p.stdout[:200]
    return 'ok' if d.get('ok') else 'REFUSED ' + d['error']['message'][:160]


if __name__ == '__main__':
    work = sys.argv[1]
    os.makedirs(work, exist_ok=True)
    if not os.path.isdir(os.path.join(work, '.git')):
        subprocess.run(['git', 'init', '-q', '-b', 'main'], cwd=work, check=True)
    for line in sys.stdin.read().splitlines():
        if line.strip():
            print(f"{line} => {probe(work, line)}", flush=True)
