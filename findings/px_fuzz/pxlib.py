"""PX fuzz library: run lci's loader (pxload) and the oracle over cases. Env: PXDIR (scratch: pxload, npm/, root/)."""
import base64, json, os, subprocess, concurrent.futures as cf
PX = os.environ.get('PXDIR', '/tmp/px')
HERE = os.path.dirname(os.path.abspath(__file__))


def _run(cmd, lines, env=None, cwd=None):
    r = subprocess.run(cmd, input='\n'.join(lines) + '\n', capture_output=True, text=True, env=env, cwd=cwd)
    out = {}
    for l in r.stdout.split('\n'):
        try:
            o = json.loads(l)
        except ValueError:
            continue
        out[o['id']] = o
    if len(out) != len(lines):
        print('WARN', cmd[0], len(out), 'of', len(lines), r.stderr[-1500:])
    return out


def lines(cases, kind='wf'):
    return [json.dumps({'ID': k, 'Kind': kind, 'B64': base64.b64encode(v if isinstance(v, bytes) else v.encode('utf-8', 'surrogatepass')).decode()}) for k, v in cases.items()]


def lci(cases, kind='wf'):
    return _run([PX + '/pxload', PX + '/root'], lines(cases, kind), cwd=PX)


def oracle(cases, kind='wf', workers=2):
    ls = lines(cases, kind)
    n = max(1, (len(ls) + workers - 1) // workers)
    env = dict(os.environ, PXNPM=PX + '/npm', PXACTION=PX + '/sch/action_yaml.json')
    out = {}
    with cf.ThreadPoolExecutor(workers) as ex:
        for o in ex.map(lambda i: _run(['node', '--stack-size=4000', HERE + '/oracle.mjs'], ls[i:i + n], env=env), range(0, len(ls), n)):
            out.update(o)
    return out
