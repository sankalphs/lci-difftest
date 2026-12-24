#!/usr/bin/env python3
"""MQ: full run against partial runs of one fixture (--job, --workflow), plan and list, on the local lci.

Usage: mq_tool.py <mode> <fixture>...      mode: shared | isolate | hosted | cache | dirty
Env: DT (own work folder), LCI. Needs out/<fixture>/meta.json (published). One lci at a time.
Prints one line per difference and a count line per fixture.
"""
import json, os, random, re, shutil, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DT = os.environ['DT']  # work folder
LCI = os.environ.get('LCI', 'lci')
MARK = re.compile(r'^DIFF::([A-Za-z0-9_.\-]+)=(.*)$')
os.environ['DT_HOME'], os.environ['DIFFTEST_WORK'] = DT + '/home', DT + '/work'
sys.path.insert(0, ROOT + '/harness')
import linux_host as H


def env():
    e = H.clean_env()
    e['TMPDIR'] = DT + '/tmp'
    e['XDG_STATE_HOME'] = DT + '/home/.local/state'
    return e


E = env()
N = {'runs': 0, 'jobcmp': 0, 'plancmp': 0}


def sh(cmd, cwd=None, t=150):
    return subprocess.run(cmd, cwd=cwd, env=E, capture_output=True, text=True, errors='replace', timeout=t)


def clone(fx, dst):
    m = json.load(open(f'{ROOT}/out/{fx}/meta.json'))
    if os.path.realpath(dst).startswith(DT + '/work/') and os.path.exists(dst):
        shutil.rmtree(dst)
    r = sh(['git', 'clone', '-q', '--single-branch', '--branch', m['branch'], H.D.URL, dst])
    if r.returncode:
        raise SystemExit('clone ' + r.stderr)
    for a in (['checkout', '-q', '-B', m['branch'], m['sha']], ['branch', '--unset-upstream'],
              ['update-ref', '-d', 'refs/remotes/origin/' + m['branch']]):
        sh(['git', '-C', dst] + a)


def lci(w, *a):
    N['runs'] += 1
    try:
        p = sh([LCI] + list(a) + ['--json'], w)
    except subprocess.TimeoutExpired:
        return {'exit': 'timeout', 'env': {}, 'res': {}}
    try:
        j = json.loads(p.stdout)
    except ValueError:
        return {'exit': p.returncode, 'env': {}, 'res': {}, 'bad': p.stdout[-300:] + p.stderr[-300:]}
    res = j.get('result') or {}
    if res.get('log_dir') and os.path.exists(res['log_dir'] + '/result.json'):
        res = dict(json.load(open(res['log_dir'] + '/result.json')), log_dir=res['log_dir'], warnings=j.get('warnings') or res.get('warnings'))
    return {'exit': p.returncode, 'env': j, 'res': res}


def norm(res):
    """leg table: key -> (status, reason, steps, markers, exit codes)"""
    out = {}
    for j in res.get('jobs') or []:
        legs = j.get('legs') or []
        if not legs:
            out[(j['key'], None)] = dict(name=j['name'], st=j['status'], why=j['reason'], err=j.get('error', ''), steps=[], marks={}, job=j['status'])
        for l in legs:
            marks = {}
            for s in l.get('steps') or []:
                p = os.path.join(res['log_dir'], s.get('log') or '')
                if s.get('log') and os.path.isfile(p):
                    for ln in open(p, encoding='utf-8', errors='replace'):
                        m = MARK.match(ln.rstrip('\r\n'))
                        if m:
                            marks[m.group(1)] = m.group(2)
            out[(j['key'], l['index'])] = dict(name=l['name'], st=l['status'], why=l['reason'], err=l.get('error', '') or j.get('error', ''),
                                               steps=[(s['name'], s.get('conclusion') or s.get('status')) for s in l.get('steps') or []], marks=marks, job=j['status'])
    return out


def clean(w):
    sh(['git', '-C', w, 'checkout', '-q', '-f', '.']); sh(['git', '-C', w, 'clean', '-fdxq'])


def expect_exit(tab, sel):
    return None


def cmp_part(fx, tag, full, part, sel, d):
    a, b = norm(full['res']), norm(part['res'])
    want = {k for k in a if k[0] in sel}
    N['jobcmp'] += len(want)
    for k in sorted(want | {k for k in b if k[0] in sel}, key=str):
        x, y = a.get(k), b.get(k)
        if x is None or y is None:
            d.append(f'{tag}: {k} only in {"part" if x is None else "full"}: {x or y}')
            continue
        for f in ('name', 'st', 'why', 'steps', 'marks', 'err'):
            if x[f] != y[f] and not (y['why'] == 'success:cached' and f in ('why', 'steps', 'marks')):
                d.append(f'{tag}: {k} {f}: full={x[f]!r} part={y[f]!r}')
    # ok and exit code follow the selected jobs
    bad = any(v['job'] in ('failure', 'cancelled') for k, v in b.items())
    if part['res'].get('ok') is not None and part['res']['ok'] == bad:
        d.append(f'{tag}: ok={part["res"]["ok"]} but failing jobs={bad}')
    if part['exit'] not in (0, 1) or (part['exit'] == 0) != bool(part['res'].get('ok')):
        d.append(f'{tag}: exit {part["exit"]} ok={part["res"].get("ok")} {json.dumps(part["env"].get("error"))[:300]} {part.get("bad", "")}')
    if part['res'].get('full'):
        d.append(f'{tag}: full is true')


def cmp_plan(tag, plan, run, d):
    """plan --json against the run with the same selection"""
    if plan['exit'] != 0:
        d.append(f'{tag}: plan exit {plan["exit"]} {json.dumps(plan["env"].get("error"))[:300]}, run exit {run["exit"]}')
        return
    p = {j['key']: j for w in plan['res'].get('workflows', []) for j in w.get('jobs') or []}
    r = {j['key']: j for j in run['res'].get('jobs') or []}
    N['plancmp'] += len(p)
    # a call that is skipped at run time lists only the call job (#66)
    p = {k: v for k, v in p.items() if k in r or not any(r.get(k[:i], {}).get('status') == 'skipped' for i, c in enumerate(k) if c == '/')}
    if set(p) != set(r):
        d.append(f'{tag}: plan jobs - run jobs {sorted(set(p) - set(r))}, run - plan {sorted(set(r) - set(p))}')
    pos = {k: i for i, k in enumerate(p)}
    if [k for k in p if k in r] != [k for k in r if k in p]:
        d.append(f'{tag}: job order plan {list(p)} run {list(r)}')
    for k in p:
        if k not in r:
            continue
        a, b = p[k], r[k]
        if a['status'] in ('skip', 'unsupported') and (b['status'] not in ('skipped', 'unsupported') or a['reason'] != b['reason']):
            d.append(f'{tag}: {k} plan {a["status"]} {a["reason"]}, run {b["status"]} {b["reason"]}')
        if a['status'] == 'run' and b['status'] == 'skipped' and not a['needs'] and a.get('if_result') not in ('deferred', '') and b['reason'] == 'skip:if-false':
            d.append(f'{tag}: {k} plan run if={a.get("if_result")}, run skipped {b["reason"]}')
        if a['status'] == 'run' and not a.get('matrix_at_run_time') and not a.get('runs_on_at_run_time') and b['status'] != 'skipped':
            pl, rl = [l['name'] for l in a['legs']], [l['name'] for l in b.get('legs') or []]
            if pl != rl and not any('${{' in x for x in pl):
                d.append(f'{tag}: {k} legs plan {pl} run {rl}')
            for l, m in zip(a['legs'], b.get('legs') or []):
                ps, rs = [s['name'] for s in l.get('steps') or []], [s['name'] for s in m.get('steps') or []]
                if rs and ps != rs[:len(ps)] and not any('${{' in str(x) for x in ps):
                    d.append(f'{tag}: {k}[{l["index"]}] steps plan {ps} run {rs}')
                for s, t in zip(l.get('steps') or [], m.get('steps') or []):
                    if s.get('status') == 'skip' and t.get('status') not in ('skipped',):
                        d.append(f'{tag}: {k} step {s["name"]!r} plan skip {s.get("reason")}, run {t.get("status")}')


def one(mode, fx, rnd):
    w = f'{DT}/work/{fx}'
    clone(fx, w)
    d = []
    fl = {'shared': ['--no-cache'], 'isolate': ['--no-cache', '--isolate'], 'hosted': ['--no-cache', '--hosted'], 'cache': [], 'dirty': []}[mode]
    fl += H.D.cfg(fx).get('lci_args', [])
    if mode == 'dirty':
        open(w + '/mq-dirty.txt', 'w').write('x\n')
    plan = lci(w, 'plan', '--os-policy', 'strict')
    full = lci(w, 'run', '--os-policy', 'strict', *(fl or ['--no-cache']))   # cache: the partial runs fill the cache
    if mode != 'dirty': clean(w)
    if not full['res'].get('jobs'):
        print(fx, mode, 'NO JOBS', full['exit'], json.dumps(full['env'].get('error'))[:200])
        return
    if full['res'].get('invalid_workflows'):
        print(fx, mode, 'SKIPPED: invalid workflow file (ADR 0135)')
        return
    cmp_plan('full', plan, full, d)
    st = lci(w, 'status', '--local')
    if mode == 'shared' and (st['res'].get('guard') is None) != (full['res']['ok'] and not full['res'].get('gaps') and full['res']['summary']['jobs_passed'] > 0):
        d.append(f'status after full: guard {st["res"].get("guard")} ok={full["res"]["ok"]} gaps={full["res"].get("gaps")}')
    keys = [j['key'] for j in full['res']['jobs']]
    g0 = (st['res'].get('guard') or {}).get('code')
    lst = lci(w, 'list')
    lk = [j.get('key') for x in lst['res'].get('workflows', []) for j in x.get('jobs', [])]
    pk = [j['key'] for x in plan['res'].get('workflows', []) for j in x.get('jobs') or []]
    pk = [k for k in pk if k.count('/') == 1]
    ran = {(j['key'], l['index']) for j in full['res']['jobs'] for l in j.get('legs') or [] if l.get('steps')}
    for f in ('skipped', 'shimmed'):
        q = [{(x['job'], x['leg'], x['step'], x.get('reason') or x.get('shim') or x.get('action')) for x in r['res'].get(f) or [] if (x['job'], x['leg']) in ran} for r in (plan, full)]
        q[1] = {x for x in q[1] if x[3] not in ('skip:if-false', 'skip:prior-failure')}
        if q[0] != q[1]:
            d.append(f'{f}: plan only {sorted(q[0] - q[1])} run only {sorted(q[1] - q[0])}')
    if [k for k in lk if k in pk] != pk:
        d.append(f'list keys {lk} plan keys {pk}')
    runnable = [j['key'] for j in full['res']['jobs']]
    sels = [[k] for k in runnable]
    M = int(os.environ.get('MAXSEL', '14'))
    if len(runnable) > M:
        rnd.shuffle(sels); sels = sels[:M]
    if len(runnable) > 2:
        sels += [rnd.sample(runnable, 2) for _ in range(3 if M > 10 else 2)]
    wfs = sorted({k.split('/')[0] for k in runnable})
    sels = [('--job', s) for s in sels] + ([('--workflow', [x]) for x in wfs[:4]] if wfs else [])
    for flag, s in sels:
        arg = ','.join(x.replace(',', '\\,') for x in s)
        part = lci(w, 'run', '--os-policy', 'strict', flag, arg, *fl)
        if mode != 'dirty': clean(w)
        sel = {k for k in keys if (k in s if flag == '--job' else k.split('/')[0] in s)}
        tag = f'{flag} {arg}'
        p2 = lci(w, 'plan', '--os-policy', 'strict', flag, arg)
        pulled = set((p2['res'].get('selection') or {}).get('pulled_in') or [])
        cmp_part(fx, tag, full, part, sel | pulled, d)
        cmp_plan(tag, p2, part, d)
        if mode == 'shared':
            st = lci(w, 'status', '--local')['res']
            if (st.get('guard') or {}).get('code') != g0 or st['local']['full'] or st['local']['ok'] != part['res'].get('ok') or st['local']['run_id'] != part['res'].get('run_id'):
                d.append(f'{tag}: status guard={st.get("guard")} local={json.dumps(st.get("local"))[:300]}')
    if mode == 'cache':   # full run again after the partial runs: legs from the cache, same results
        again = lci(w, 'run', '--os-policy', 'strict')
        a, b = norm(full['res']), norm(again['res'])
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b or a[k]['st'] != b[k]['st'] or a[k]['name'] != b[k]['name'] or (b[k]['why'] != 'success:cached' and a[k]['why'] != b[k]['why']):
                d.append(f'full again: {k} {a.get(k)} -> {b.get(k)}')
            elif b[k]['why'] != 'success:cached' and a[k]['marks'] != b[k]['marks']:
                d.append(f'full again: {k} marks {a[k]["marks"]} -> {b[k]["marks"]}')
    print(f'== {fx} {mode}: jobs {len(keys)}, selections {len(sels)}, diffs {len(d)}')
    for x in d[:40]:
        print('  ', x[:700])


if __name__ == '__main__':
    mode = sys.argv[1]
    for fx in sys.argv[2:]:
        try:
            one(mode, fx, random.Random(fx))
        except Exception as e:
            print(fx, mode, 'ERROR', type(e).__name__, str(e)[:300])
        sys.stdout.flush()
    print('COUNT', json.dumps(N))
