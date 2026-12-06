#!/usr/bin/env python3
"""local.py, but the branch can stay pushed at an older commit.

Usage: as local.py. With U_BEFORE=<sha> in the environment, after local.py deletes
refs/remotes/origin/<branch>, the ref is set to <sha>: lci then sees a push that
updates a branch whose remote tip is <sha> (fast-forward or forced), as GitHub does.
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import local  # noqa: E402

_run = subprocess.run


def run(cmd, *a, **kw):
    r = _run(cmd, *a, **kw)
    before = os.environ.get('U_BEFORE')
    if before and isinstance(cmd, list) and 'update-ref' in cmd and '-d' in cmd:
        ref = cmd[cmd.index('-d') + 1]
        _run(cmd[:cmd.index('update-ref')] + ['update-ref', ref, before], check=True)
    return r


subprocess.run = run
local.subprocess.run = run

if __name__ == '__main__':
    local.main()
