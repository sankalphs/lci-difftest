#!/usr/bin/env python3
"""harness/local.py with a dirty working tree made before lci runs (YV).

The clone is at D, the published commit (what GitHub runs). The setup makes a
commit B from the index only (HEAD = B), so the working tree still holds D:
the differences D - B are uncommitted changes, which an isolated leg copies
(ADR 0121). Then the work-tree ops run.

Environment: YV_CFG = base64 of JSON {"base": [...], "work": [...]}.
base ops (index only, before commit B):
  {"write": path, "text": t}          B has path = t (100644)
  {"rm": path}                        B lacks path (the file stays as untracked)
  {"chmod": path, "x": "-x"|"+x"}    mode in B
  {"gitlink": path, "sha": s}         B has a gitlink at s
work ops (after commit B, in the working tree):
  {"subinit": path, "sha": s, "url": u}  init the submodule (B's gitlink), then check out s inside it
  {"clone": path, "sha": s, "url": u}    a plain repo at path, HEAD s
  {"stage": [paths]}                  git add the paths
  {"sh": cmd}                         run a shell command (bash on both hosts)
"""
import base64, json, os, subprocess, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'harness'))
import local  # noqa: E402

_run = subprocess.run
CFG = json.loads(base64.b64decode(os.environ.get('YV_CFG') or 'e30=').decode())
ENV = dict(os.environ, GIT_AUTHOR_NAME='difftest', GIT_AUTHOR_EMAIL='difftest@example.invalid',
           GIT_COMMITTER_NAME='difftest', GIT_COMMITTER_EMAIL='difftest@example.invalid',
           GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.postBuffer', GIT_CONFIG_VALUE_0='1048576')


def git(cwd, *a, inp=None):
    p = _run(['git', '-C', cwd] + list(a), input=inp, capture_output=True, text=True, env=ENV)
    if p.returncode:
        raise SystemExit('git %s: %s%s' % (' '.join(a), p.stdout, p.stderr))
    return p.stdout.strip()


def setup(work):
    if not CFG:
        return
    for op in CFG.get('base', []):
        if 'write' in op:
            blob = git(work, 'hash-object', '-w', '--stdin', inp=op['text'])
            git(work, 'update-index', '--add', '--cacheinfo', '100644,%s,%s' % (blob, op['write']))
        elif 'rm' in op:
            git(work, 'update-index', '--force-remove', '--', op['rm'])
        elif 'chmod' in op:
            git(work, 'update-index', '--chmod=' + op['x'], '--', op['chmod'])
        elif 'link' in op:
            blob = git(work, 'hash-object', '-w', '--stdin', inp=op['target'])
            git(work, 'update-index', '--add', '--cacheinfo', '120000,%s,%s' % (blob, op['link']))
        elif 'gitlink' in op:
            git(work, 'update-index', '--add', '--cacheinfo', '160000,%s,%s' % (op['sha'], op['gitlink']))
        else:
            raise SystemExit('bad base op %r' % op)
    if CFG.get('base'):
        git(work, 'commit', '-q', '-m', 'yv base B (index only)')
    for op in CFG.get('work', []):
        if 'subinit' in op:
            git(work, 'submodule', 'update', '--init', '--depth', '1', '--', op['subinit'])
            sub = os.path.join(work, op['subinit'])
            git(sub, 'fetch', '-q', '--depth', '1', op['url'], op['sha'])
            git(sub, 'checkout', '-q', op['sha'])
        elif 'clone' in op:
            sub = os.path.join(work, op['clone'])
            os.makedirs(sub, exist_ok=True)
            git(sub, 'init', '-q')
            git(sub, 'fetch', '-q', '--depth', '1', op['url'], op['sha'])
            git(sub, 'checkout', '-q', op['sha'])
        elif 'stage' in op:
            git(work, 'add', '--', *op['stage'])
        elif 'sh' in op:
            p = _run(['bash', '-c', op['sh']], cwd=work, capture_output=True, text=True, env=ENV)
            if p.returncode:
                raise SystemExit('sh %r: %s%s' % (op['sh'], p.stdout, p.stderr))
        else:
            raise SystemExit('bad work op %r' % op)
    st = git(work, 'status', '--porcelain=v1', '--ignore-submodules=none')
    msg = 'yv setup HEAD ' + git(work, 'rev-parse', 'HEAD')[:10] + ' status:\n' + st
    print(msg.encode('ascii', 'backslashreplace').decode(), file=sys.stderr)


def run(cmd, *a, **kw):
    if isinstance(cmd, list) and len(cmd) > 1 and os.path.basename(cmd[0]).lower().startswith('lci') and cmd[1] == 'run':
        setup(kw.get('cwd'))
    return _run(cmd, *a, **kw)


subprocess.run = run
local.subprocess.run = run

if __name__ == '__main__':
    local.main()
