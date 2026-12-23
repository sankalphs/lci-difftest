#!/usr/bin/env python3
"""PS: per-file compare of many small workflows (Linux only).
  ps_tool.py run <fx>...    publish, lci run, wait for GitHub (max PS_WAIT s), compare
  ps_tool.py lci|gh|cmp <fx>...
"""
import sys, os, json, subprocess, time, glob, concurrent.futures as cf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(R, 'harness'))
import linux_host as L, difftest as D, local as LO
_S='/tmp/lci-difftest-scratch/dt/ps/'; os.environ.setdefault('DT_HOME', _S+'home'); os.environ.setdefault('DIFFTEST_WORK', _S+'work')
WAIT = int(os.environ.get('PS_WAIT', '900'))

def lci(fx):
    m = D.meta(fx); env = L.clean_env()
    w = os.path.join(env['DIFFTEST_WORK'], 'ps-' + fx)
    subprocess.run(['rm', '-rf', w]); b = m['branch']
    g = lambda *a, **k: subprocess.run(['git', '-C', w, *a], env=env, capture_output=True, **k)
    subprocess.run(['git', 'clone', '-q', '--branch', b, D.URL, w], check=True, env=env)
    g('branch', '--unset-upstream'); g('update-ref', '-d', 'refs/remotes/origin/' + b)
    p = subprocess.run(['timeout', '-k', '5', os.environ.get('PS_LCI_MAX', '900'), os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', '--no-cache', '--parallel', '3']
                       + D.cfg(fx).get('lci_args', []), cwd=w, env=env, capture_output=True, text=True, errors='replace')
    try: j = json.loads(p.stdout)
    except Exception: j = {'raw': p.stdout[-2000:] + p.stderr[-2000:]}
    r = j.get('result') or {}; ld = r.get('log_dir') or ''
    full = json.load(open(ld + '/result.json')) if os.path.exists(ld + '/result.json') else r
    res = {'exit': p.returncode, 'error': j.get('error'), 'raw': j.get('raw'), 'invalid': {}, 'jobs': {}, 'gaps': full.get('gaps'), 'log_dir': ld, 'annot': full.get('annotations')}
    for i in (full.get('invalid_workflows') or r.get('invalid_workflows') or []):
        res['invalid'][os.path.basename(i.get('file') or i.get('path') or i.get('workflow') or '?')] = i
    for jb in full.get('jobs', []):
        wf = jb['key'].split('/')[0]
        for leg in jb.get('legs') or [dict(jb, steps=[])]:
            mk = {}
            for st in leg.get('steps') or []:
                f = os.path.join(ld, st.get('log') or '')
                if st.get('log') and os.path.isfile(f): mk.update(LO.markers_from(open(f, errors='replace').read()))
            res['jobs'][wf + '/' + (leg.get('name') or jb['id'])] = {'c': LO.norm_status(leg.get('status')), 'why': (leg.get('reason') or '') + ' ' + (leg.get('error') or ''),
                'steps': [[s.get('name'), LO.norm_status(s.get('conclusion') or s.get('status'))] for s in leg.get('steps') or []], 'm': mk}
    json.dump(res, open(os.path.join(D.out_dir(fx), 'ps-lci.json'), 'w'), indent=1); print('lci', fx, p.returncode, flush=True)

def gh(fx):
    m = D.meta(fx); t0 = time.time(); runs = []
    while time.time() - t0 < WAIT:
        runs = []
        for pg in (1, 2):
            x = D.api(f'repos/{D.REPO}/actions/runs?head_sha={m["sha"]}&per_page=100&page={pg}')['workflow_runs']; runs += x
            if len(x) < 100: break
        if runs and time.time() - m['pushed'] > 45 and all(r['status'] == 'completed' for r in runs): break
        time.sleep(15)
    res = {'runs': {}, 'jobs': {}}
    def one(r):
        wf = os.path.basename(r['path']); js = {}
        if r['conclusion'] == 'startup_failure': return wf, r, js
        for pg in (1, 2):
            x = D.api(f'repos/{D.REPO}/actions/runs/{r["id"]}/jobs?per_page=100&page={pg}')['jobs']
            for j in x:
                log = ''
                if j.get('conclusion') not in ('skipped', None):
                    try: log = L.sh(['gh', 'api', f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs'])
                    except subprocess.CalledProcessError: pass
                    open(os.path.join(D.out_dir(fx), f'gh-{wf}-{j["id"]}.log'), 'w').write(log)
                js[wf + '/' + j['name']] = {'c': j['conclusion'] or j['status'], 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []],
                    'm': LO.markers_from('\n'.join(D.TS.sub('', l) for l in log.splitlines())), 'url': j['html_url'], 'id': j['id']}
            if len(x) < 100: break
        return wf, r, js
    with cf.ThreadPoolExecutor(6) as ex:
        for wf, r, js in ex.map(one, runs):
            res['runs'][wf] = {'c': r['conclusion'] or r['status'], 'url': r['html_url'], 'name': r['name'], 'title': r['display_title'], 'n': len(js)}
            res['jobs'].update(js)
    json.dump(res, open(os.path.join(D.out_dir(fx), 'ps-gh.json'), 'w'), indent=1); print('gh', fx, len(res['runs']), 'runs', flush=True)

def cmp(fx):
    o = D.out_dir(fx); G = json.load(open(o + '/ps-gh.json')); l = json.load(open(o + '/ps-lci.json'))
    out = [f'# {fx}  lci exit {l["exit"]} {json.dumps(l["error"])[:300]} {(l["raw"] or "")[:600]}']
    files = sorted(os.path.basename(p) for p in glob.glob(f'{R}/fixtures/{fx}/.github/workflows/*.y*ml'))
    for f in files:
        g = G['runs'].get(f); gj = {k: v for k, v in G['jobs'].items() if k.startswith(f + '/')}; lj = {k: v for k, v in l['jobs'].items() if k.startswith(f + '/')}
        gs = 'norun' if not g else ('REFUSED' if not g['n'] and g['c'] in ('failure', 'startup_failure') else g['c'])
        inv = l['invalid'].get(f); ls = 'REFUSED' if inv else ('norun' if not lj else 'success' if all(v['c'] in ('success', 'skipped', 'cached') for v in lj.values()) else 'failure')
        d = []
        if gs != ls: d.append(f'GH={gs} lci={ls}')
        for k in sorted(set(gj) | set(lj)):
            a, b = gj.get(k), lj.get(k)
            if not a or not b: d.append(f'job {k}: only {"lci " + b["c"] + " " + b["why"] if b else "GH " + a["c"]}'); continue
            if a['c'] != b['c']: d.append(f'job {k}: GH={a["c"]} lci={b["c"]} {b["why"]}')
            for mk in sorted(set(a['m']) | set(b['m'])):
                if a['m'].get(mk) != b['m'].get(mk): d.append(f'  {k} {mk}: GH={a["m"].get(mk)!r} lci={b["m"].get(mk)!r}')
            sa = [s for s in a['steps'] if not D.SKIP_GH_STEPS.match(s[0])]; sb = [s for s in b['steps'] if not D.SKIP_GH_STEPS.match(s[0] or '')]
            if sa != sb: d.append(f'  {k} steps: GH={[s for s in sa if s not in sb]} lci={[s for s in sb if s not in sa]}')
        out.append(('DIFF ' if d else 'same ') + f + f' [{gs}] ' + ((inv or {}).get('message') or (inv or {}).get('error') or '' if inv else '')[:230] + (' ' + g['url'] if g and d else ''))
        out += ['     ' + x for x in d]
    if l['gaps']: out.append('gaps: ' + json.dumps(l['gaps'])[:1500])
    t = '\n'.join(map(str, out)); open(o + '/ps-report.md', 'w').write(t); print(t, flush=True)

if __name__ == '__main__':
    c, fs = sys.argv[1], sys.argv[2:]
    if c == 'run':
        for f in fs: D.publish(f)
        with cf.ThreadPoolExecutor(2) as ex:
            for x in [ex.submit(fn, f) for fn in (lci, gh) for f in fs]:
                try: x.result()
                except Exception as e: print('ERR', repr(e)[:500])
        for f in fs: cmp(f)
    else:
        for f in fs: {'lci': lci, 'gh': gh, 'cmp': cmp}[c](f)
