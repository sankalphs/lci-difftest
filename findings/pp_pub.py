#!/usr/bin/env python3
"""Publish a fixture with a real history (change detection): pp_pub.py <fixture>

fx/<fixture>-base: the tree without .github. fx/<fixture>: base, then one commit per entry of "history" in difftest.json
([message, {path: appended text}]), the last one with .github. Then run harness/linux_host.py gh|linux|compare <fixture>.
"""
import json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D  # noqa: E402

ID = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
          GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid')
for n in sys.argv[1:]:
    src, t = os.path.join(ROOT, 'fixtures', n), tempfile.mkdtemp(prefix='pp-')
    g = lambda *a: subprocess.run(['git', '-C', t, *a], check=True, env=ID, capture_output=True, text=True).stdout.strip()
    shutil.copytree(src, t, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.github', 'node_modules'))
    g('init', '-q', '-b', 'fx/%s-base' % n); g('add', '-A'); g('commit', '-qm', 'chore: base of ' + n)
    g('checkout', '-qb', 'fx/' + n)
    hist = D.cfg(n)['history']
    for i, (msg, files) in enumerate(hist):
        for p, text in files.items():
            with open(os.path.join(t, p), 'a') as f:
                f.write(text)
        if i == len(hist) - 1:
            shutil.copytree(os.path.join(src, '.github'), os.path.join(t, '.github'))
        g('add', '-A'); g('commit', '-qm', msg)
    sha = g('rev-parse', 'HEAD')
    for msg, files in D.cfg(n).get('base_after', []):  # commits that main gets after the branch was made
        g('checkout', '-q', 'fx/%s-base' % n)
        for p, text in files.items():
            with open(os.path.join(t, p), 'a') as f:
                f.write(text)
        g('commit', '-qam', msg)
    for b in ('fx/%s-base' % n, 'fx/' + n):
        subprocess.run(['git', '-C', t, 'push', '-q', '--force', D.URL, b], check=True)
    json.dump({'name': n, 'branch': 'fx/' + n, 'sha': sha, 'pushed': time.time()},
              open(os.path.join(D.out_dir(n), 'meta.json'), 'w'), indent=1)
    shutil.rmtree(t); print('published', n)
