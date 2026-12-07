"""Print DIFF:: markers for runner dirs, file-command files and github.* values.

Env input: G_<name> = an expression value from the run: script or step env.
Argument: a label prefix.
"""
import os, sys

P = sys.argv[1] if len(sys.argv) > 1 else 'r'
env = os.environ


def out(k, v):
    print(f'DIFF::{P}.{k}={v}', flush=True)


def norm(p):
    return os.path.normcase(os.path.normpath(p)) if p else ''


ws = norm(env.get('GITHUB_WORKSPACE'))
for k in ('RUNNER_TEMP', 'RUNNER_TOOL_CACHE', 'RUNNER_WORKSPACE', 'HOME', 'GITHUB_WORKSPACE', 'USERPROFILE',
          'TEMP', 'TMP', 'TMPDIR'):
    p = env.get(k)
    if p is None:
        out(f'dir.{k}', 'unset')
        continue
    s = []
    s.append('isdir' if os.path.isdir(p) else 'nodir')
    s.append('abs' if os.path.isabs(p) else 'rel')
    s.append('w' if os.access(p, os.W_OK) else 'ro')
    n = norm(p)
    if k != 'GITHUB_WORKSPACE' and ws:
        s.append('in_ws' if (n + os.sep).startswith(ws + os.sep) else 'out_ws')
    out(f'dir.{k}', ','.join(s))

# RUNNER_TEMP write + read, then delete
t = env.get('RUNNER_TEMP')
if t:
    f = os.path.join(t, 'yd_probe.txt')
    with open(f, 'w') as fh:
        fh.write('x')
    out('temp_write', open(f).read())
    os.remove(f)

# file-command files at step start: exist, size, under RUNNER_TEMP, distinct names
names = ('GITHUB_ENV', 'GITHUB_PATH', 'GITHUB_OUTPUT', 'GITHUB_STATE', 'GITHUB_STEP_SUMMARY')
seen = set()
for k in names:
    p = env.get(k)
    if not p:
        out(f'fc.{k}', 'unset')
        continue
    seen.add(norm(p))
    st = 'file' if os.path.isfile(p) else ('dir' if os.path.isdir(p) else 'missing')
    size = os.path.getsize(p) if st == 'file' else -1
    out(f'fc.{k}', f'{st},size={size},abs={os.path.isabs(p)}')
out('fc_distinct', len(seen))

# github.* / runner.* values given as G_*
for name, raw in sorted(env.items()):
    if name.startswith('G_'):
        out('g.' + name[2:].lower(), raw)

# context == env pairs given as Q_<name> (context) and the env var named by QE_<name>
for name, raw in sorted(env.items()):
    if name.startswith('Q_'):
        k = name[2:]
        other = env.get(env.get('QE_' + k, ''), None)
        out('q.' + k.lower(), 'envunset' if other is None else str(norm(raw) == norm(other)).lower())

# ACTIONS_* presence (never the value)
for k in ('ACTIONS_RUNTIME_URL', 'ACTIONS_RUNTIME_TOKEN', 'ACTIONS_CACHE_URL', 'ACTIONS_RESULTS_URL',
          'ACTIONS_ID_TOKEN_REQUEST_URL', 'ACTIONS_ID_TOKEN_REQUEST_TOKEN', 'ACTIONS_CACHE_SERVICE_V2',
          'ACTIONS_STEP_DEBUG', 'ACTIONS_RUNNER_DEBUG', 'RUNNER_DEBUG', 'GITHUB_TOKEN'):
    v = env.get(k)
    out('has.' + k, 'unset' if v is None else ('empty' if v == '' else 'set'))
