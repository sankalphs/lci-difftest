#!/usr/bin/env python3
"""TM: local-only repro of #421 (moved tag) and #422 (dispatch on a tag). The wb-t* tags are gone from the remote,
so origin is a local bare copy of fx/wb-tag that holds tag wb-tm1 at HEAD~1; the clone moves wb-tm1 to HEAD.
Usage: tm_tag.py <work> <lci> [extra lci args...]   (Windows: --os-policy all). Never pushes."""
import os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wb_tool  # noqa: E402

work, lci, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
GENV = dict(os.environ, **wb_tool.GENV)
if os.path.exists(work):
    shutil.rmtree(work, onerror=lambda f, p, e: (os.chmod(p, 0o700), f(p)))
os.makedirs(work)
c, bare = os.path.join(work, 'c'), os.path.join(work, 'bare.git')
subprocess.run(['git', 'clone', '-q', '-c', 'core.autocrlf=false', '-b', 'fx/wb-tag', wb_tool.URL, c], check=True, env=GENV)
subprocess.run(['git', 'clone', '-q', '--bare', c, bare], check=True)
g = lambda *a: wb_tool.git(c, *a)  # noqa: E731
old, new = g('rev-parse', 'HEAD~1'), g('rev-parse', 'HEAD')
subprocess.run(['git', '-C', bare, 'tag', 'wb-tm1', old], check=True)
g('remote', 'set-url', 'origin', bare)
g('config', 'user.name', 'tm')
g('config', 'user.email', 'tm@example.invalid')
g('tag', 'wb-tm1', new)  # moved: local HEAD, remote HEAD~1
g('tag', 'wb-tm5', new)  # new tag: not on the remote
print('old', old[:10], 'new', new[:10])


def run(label, args):
    print(f'== {label}: lci run {" ".join(args)}')
    p = subprocess.run([lci, 'run', '--json', '--parallel', '1'] + extra + args, cwd=c, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    import json
    try:
        out = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        print('   raw:', p.stdout[-600:], p.stderr[-600:])
        return
    wb_tool.show_result(out, p)


g('checkout', '-q', 'wb-tm1')
run('moved-tag', ['--tag', 'wb-tm1', '--workflow', 'wb-tag-ctx.yml', '--job', 'ctx'])
run('new-tag', ['--tag', 'wb-tm5', '--workflow', 'wb-tag-ctx.yml', '--job', 'ctx'])
run('disp-tag', ['--event', 'workflow_dispatch', '--tag', 'wb-tm5', '--workflow', 'wb-tag-disp.yml', '--inputs', '{"dry_run":false}'])
run('disp-tag-rerun', ['--rerun', 'last'])
