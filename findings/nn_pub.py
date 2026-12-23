#!/usr/bin/env python3
"""NN: publish a fixture with a real history. nn_pub.py <fixture>...

findings/nn_hist/<fixture>.sh runs (bash -e) in an empty repository on branch fx/<fixture>. It has the functions
  c <msg> [<file> <text>]   append text to file and commit (dates one hour apart, 2026-01-05 on)
  tree                      copy the fixture without .github
  wf                        copy .github
A branch "pre" is pushed first to fx/<fixture> (so the push has a before); other branches fx/<fixture>-* are pushed too.
Without a history file: base commit (tree), then "ci: workflow".
Then: harness/linux_host.py gh <fixture>, findings/nn_local.py <fixture>.
"""
import json, os, shutil, subprocess, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D  # noqa: E402

PRE = r'''
export GIT_AUTHOR_NAME=difftest GIT_AUTHOR_EMAIL=difftest@example.invalid GIT_COMMITTER_NAME=difftest GIT_COMMITTER_EMAIL=difftest@example.invalid
T=1767600000
tick() { T=$((T+3600)); export GIT_AUTHOR_DATE="@$T +0200" GIT_COMMITTER_DATE="@$T +0200"; }
c() { tick; if [ $# -ge 3 ]; then mkdir -p "$(dirname "$2")"; printf '%s\n' "$3" >> "$2"; fi; git add -A; git commit -q --allow-empty -m "$1"; }
tree() { (cd "$SRC" && tar cf - --exclude=.github --exclude=difftest.json .) | tar xf -; }
wf() { cp -r "$SRC/.github" .; }
'''
for n in sys.argv[1:]:
    src, t = os.path.join(ROOT, 'fixtures', n), tempfile.mkdtemp(prefix='nn-')
    h = os.path.join(ROOT, 'findings', 'nn_hist', n + '.sh')
    body = open(h).read() if os.path.exists(h) else "tree; c 'chore: base'\nwf; c 'ci: workflow'\n"
    g = lambda *a: subprocess.run(['git', '-C', t, *a], check=True, capture_output=True, text=True).stdout.strip()
    g('init', '-q', '-b', 'fx/' + n)
    subprocess.run(['bash', '-e', '-c', PRE + body], cwd=t, check=True, env=dict(os.environ, SRC=src, N=n))
    sha = g('rev-parse', 'fx/' + n)
    heads = g('for-each-ref', '--format=%(refname:short)', 'refs/heads').split()
    push = lambda *s: subprocess.run(['git', '-c', 'http.postBuffer=1048576', '-C', t, 'push', '-q', '--force', D.URL, *s], check=True)
    before = None
    if 'pre' in heads:
        before = g('rev-parse', 'pre')
        push('pre:refs/heads/fx/' + n)
    extra = [b for b in heads if b.startswith('fx/' + n + '-')]
    if extra:
        push(*extra)
    push('fx/' + n)
    json.dump({'name': n, 'branch': 'fx/' + n, 'sha': sha, 'before': before, 'pushed': time.time()},
              open(os.path.join(D.out_dir(n), 'meta.json'), 'w'), indent=1)
    shutil.rmtree(t)
    print('published', n, sha[:10], before)
