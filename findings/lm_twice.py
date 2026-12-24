#!/usr/bin/env python3
"""LM: the second run of a commit must answer as the first one (Linux only).

For each fixture that the safety filter of lc_sweep.py lets run on a host (no docker): a new repository with the fixture,
then  A1, A2 = lci run (leg cache on, the second run is cached),  B1, B2 = --no-cache in another clone,  I1, I2 = --isolate --no-cache
(the second run reuses the slots). A2 is compared with B2 and I2 with I1: conclusions, markers, outputs, annotations, gaps, parity,
missing secrets, skipped steps, warnings, exit code.
  LM_ROOT=<own folder> LCI=<lci> lm_twice.py <seconds> <shard> <shards> | one <fixture>...
"""
import json, os, re, shutil, subprocess, sys, time
sys.dont_write_bytecode = True
F = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, F)
import lm_walk as L
os.environ.setdefault('LC_WORK', L.ROOT)
import lc_sweep as C
FX = os.path.join(os.path.dirname(F), 'fixtures')
NOISE = re.compile(r'\b[0-9a-f]{40}\b|\b\d{8}T\d{6}Z-[0-9a-f]{4}\b|/lci-temp-\d+|/lci-slots/[0-9a-f]+|\d+(\.\d+)?m?s\b|/tmp/[^\s"\']*|\d{10,}|/[^\s"\']*/w/t\d+[^\s"\']*')
def norm(x): return NOISE.sub('~', json.dumps(x, sort_keys=True))


def view(w, d, r, rc):
    if (r.get('result') or {}).get('jobs') is None: return {'rc': rc, 'error': norm(r.get('error'))}
    g = w.digest(d, r); q = r['result']; v = {'rc': rc}
    try: q = dict(q, **{k: x for k, x in json.load(open(f"{d}/.git/lci/runs/{q['run_id']}/result.json")).items() if k in ('annotations', 'gaps', 'missing_secrets', 'skipped', 'failures', 'shimmed')})   # --json has a budget of 4096 bytes
    except OSError: pass
    for k, x in g.items(): v['leg ' + k] = norm([x['status'], x['reason'], sorted(x['ms'])])
    for k in ('gaps', 'missing_secrets', 'skipped', 'annotations', 'failures'): v[k] = sorted(norm({a: b for a, b in e.items() if a not in ('duration', 'seconds', 'log', 'tail')} if isinstance(e, dict) else e) for e in q.get(k) or [])
    v['shimmed'] = sorted(norm({a: b for a, b in e.items() if a in ('job', 'leg', 'uses', 'action')}) for e in q.get('shimmed') or [])
    v['parity'] = norm(q.get('parity')); v['sum'] = {k: x for k, x in (q.get('summary') or {}).items() if k in ('jobs', 'jobs_passed', 'jobs_failed', 'jobs_skipped', 'legs', 'legs_substituted', 'shimmed', 'actions_skipped', 'version_mismatches')}
    v['warn'] = sorted(norm(x) for x in q.get('warnings') or [])
    return v


def diff(a, b): return {k: (str(a.get(k))[:300], str(b.get(k))[:300]) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}


class T(L.Walk):
    def __init__(s, name, tag):
        s.proj = 'none'; s.b = f'{L.ROOT}/w/{tag}'; L.rmtree(s.b); os.makedirs(s.b); s.t = 1700000000; s.src = f'{s.b}/src'
        shutil.copytree(os.path.join(FX, name), s.src, symlinks=True); s.env = s.mkenv('a'); cfg = C.D_cfg(s.src); s.args = [x for x in cfg.get('lci_args', []) if x != '--isolate']
        for f in cfg.get('exec', []): os.chmod(f'{s.src}/{f}', 0o755)
        for a, b in (cfg.get('symlinks') or {}).items():
            os.makedirs(os.path.dirname(f'{s.src}/{a}'), exist_ok=True); os.symlink(b, f'{s.src}/{a}')
        if os.path.exists(f'{s.src}/difftest.json'): os.unlink(f'{s.src}/difftest.json')
        r = s.git(f'git init -q -b fx/{name}; git config remote.origin.url https://github.com/sankalphs/lci-difftest.git; git config remote.origin.fetch "+refs/heads/*:refs/remotes/origin/*"; git add -A; git commit -qm "fixture {name}"', s.src)
        assert r.returncode == 0, r.stderr

    def runs(s, n, a):
        env = s.mkenv(n); d = f'{s.b}/{n}/repo'; shutil.copytree(s.src, d, symlinks=True); L.sh('git reset -q --hard', d, env); out = []
        for _ in range(2): r, rc = s.lci(['run', *s.args, *a], d, env); s.miss = [k for k, x in s.digest(d, r).items() if x['status'] == 'success' and not x['cached']] if (r.get('result') or {}).get('jobs') is not None else []; out.append((view(s, d, r, rc), L.sh('git status --porcelain | head -3', d, env).stdout))
        return out


def one(name, verbose=False):
    w = T(name, f't{os.getpid()}'); res = {}
    try:
        A = w.runs('A', []); miss = w.miss; B = w.runs('B', ['--no-cache'])
        x = diff(A[1][0], B[1][0])
        if x: x = {k: v for k, v in diff(w.runs('A2', [])[1][0], w.runs('B2', ['--no-cache'])[1][0]).items() if k in x}
        if x: res['cache'] = x
        I = w.runs('I', ['--isolate', '--no-cache']); y = diff(I[0][0], I[1][0])
        if y: I = w.runs('I2', ['--isolate', '--no-cache']); y = {k: v for k, v in diff(I[0][0], I[1][0]).items() if k in y}
        if y: res['slot'] = y
        if miss and not A[0][1]: res['miss'] = miss
        if A[0][1]: res['dirty'] = A[0][1]
    except Exception as e: res['driver'] = repr(e)[:300]
    finally: L.rmtree(w.b)
    return res


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'one':
        for n in a[1:]: print(n, json.dumps(one(n), indent=1))
        sys.exit()
    end = time.time() + float(a[0]); ix = json.load(open(F + '/lc_index.json')); names = [n for n, v in sorted(ix.items()) if not v.get('why_not') and not v.get('images') and not v.get('tools')]
    import random; random.Random(5).shuffle(names); names = names[int(a[1])::int(a[2])]; os.makedirs(L.ROOT + '/res', exist_ok=True); out = f'{L.ROOT}/res/twice{a[1]}.jsonl'
    have = {json.loads(l)['n'] for l in open(out)} if os.path.exists(out) else set(); k = 0
    for n in names:
        if time.time() > end: break
        if n in have or any(x in fs for _, _, fs in os.walk(os.path.join(FX, n)) for x in ('Cargo.toml', 'package-lock.json', 'go.mod', 'pyproject.toml', 'requirements.txt', 'CMakeLists.txt')): continue   # toolchains: lm_walk.py
        if not os.path.isdir(os.path.join(FX, n)) or C.scan(os.path.join(FX, n))[0]: continue
        r = one(n); k += 1; open(out, 'a').write(json.dumps({'n': n, 'r': r}) + '\n')
        if set(r) - {'dirty', 'miss'}: print(n, {m: list(x) if isinstance(x, dict) else x for m, x in r.items()}, flush=True)
    print('done', k, 'of', len(names), flush=True)
