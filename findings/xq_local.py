#!/usr/bin/env python3
"""harness/local.py for a tag push: env XQ_TAG=<tag>. Clones the tag, stays detached at it
(no `checkout -B`), then runs local.py's lci call. Usage as local.py; pass `--tag <tag>` as lci args."""
import os, runpy, subprocess, sys

tag = os.environ.get('XQ_TAG')
real = subprocess.run


def run(cmd, *a, **kw):
    if tag and isinstance(cmd, list) and cmd[:2] == ['git', '-C'] and len(cmd) > 3:
        if cmd[3:6] == ['checkout', '-q', '-B']:
            return real(['git', '-C', cmd[2], 'checkout', '-q', '--detach', 'refs/tags/' + tag], *a, **kw)
        if cmd[3] in ('branch', 'update-ref'):
            return subprocess.CompletedProcess(cmd, 0, '', '')
    return real(cmd, *a, **kw)


subprocess.run = run
here = os.path.dirname(os.path.abspath(__file__))
sys.argv = [os.path.join(here, '..', 'harness', 'local.py')] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name='__main__')
