#!/usr/bin/env python3
"""LH: compare fixtures <base>-a, <base>-b, <base>-c with GitHub in several modes.

lh_run.py gh <base>...                    read annotations and artifact names of the finished GitHub runs -> out/<fx>/lh-gh.json
lh_run.py run <base> <mode>... [--wf x]   one clone per mode with the history A, B, C; runs each commit and compares
Modes: I  --isolate --no-cache               P  --isolate --parallel 3 --no-cache
       D  default mode, cache on, A B C, then B and --failed      AC default mode, cache on, A then C
       IC --isolate --parallel 3, cache on, --actions-cache persist, A B C A
Env: DT_HOME, DIFFTEST_WORK, LCI.
"""
import json, os, re, shutil, subprocess, sys, time, urllib.parse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D, linux_host as L, local as M  # noqa: E402


def variants(base):  # the letters that exist as fixtures
    return [v for v in 'abcdefgh' if os.path.isdir(os.path.join(ROOT, 'fixtures', base + '-' + v))]


# not compared: text that holds the workspace path (DWARF), toolchain patch level
IGNORE = ['^size$', '^sha$']
EXTRA = re.compile(r'^(Process completed with exit code|Node.js \d+ (is|actions))')


def gh_extra(fx):
    d = D.out_dir(fx); r = json.load(open(d + '/gh.json')); out = {'ann': {}, 'art': {}}
    for j, v in r['jobs'].items():
        if v['conclusion'] == 'skipped':
            continue
        out['ann'][j] = sorted([a['annotation_level'].replace('failure', 'error'), a['title'] or '', a['message'], a['path'] if a['path'] != '.github' else '', a['start_line'] if a['path'] != '.github' else 0]
                               for a in D.api('repos/%s/check-runs/%s/annotations?per_page=100' % (D.REPO, v['url'].split('/')[-1])))
    for run in r['runs']:
        wf = os.path.basename(run['path'])
        for a in D.api('repos/%s/actions/runs/%s/artifacts?per_page=100' % (D.REPO, run['id']))['artifacts']:
            out['art'][wf + '/' + a['name']] = a['size_in_bytes']  # the blob host is refused here: file lists come from the DIFF:: lines of the download jobs
    json.dump(out, open(d + '/lh-gh.json', 'w'), indent=1)
    print('gh', fx, len(out['ann']), 'jobs', sorted(out['art']))


def lci_norm(full, ld):
    jobs = {}
    for job in full.get('jobs', []):
        wf = job['key'].split('/')[0]
        for leg in job.get('legs') or [{'name': job.get('name') or job['id'], 'status': job.get('status'), 'reason': job.get('reason'), 'steps': []}]:
            steps, marks, codes, anns = [], {}, [], list(leg.get('annotations') or [])
            for st in leg.get('steps') or []:
                steps.append([st.get('name'), M.norm_status(st.get('conclusion') or st.get('status'))])
                anns += st.get('annotations') or []
                if st.get('outcome') == 'failure' and st.get('exit_code') not in (None, 0, -1):
                    codes.append(st['exit_code'])
                lp = os.path.join(ld, st.get('log') or '')
                if st.get('log') and os.path.isfile(lp):
                    marks.update(M.markers_from(open(lp, encoding='utf-8', errors='replace').read()))
            jobs[wf + '/' + leg.get('name', job['id'])] = {'conclusion': M.norm_status(leg.get('status')), 'steps': steps, 'markers': marks, 'exit_codes': codes,
                                                          'cached': bool(leg.get('cached_from')) or 'cached' in (leg.get('reason') or ''), 'reason': leg.get('reason') or '', 'ann': anns, 'error': leg.get('error') or ''}
    return jobs


WS = re.compile(r'/home/runner/work/lci-difftest/lci-difftest|/\S*?/lci-slots/[^/]+/w/[^/\s]+|/opt/hostedtoolcache\S*/work/[^/]+/[^/\s]+|/\S*/dt/lh/work/[A-Z]+-lh-[^/\s]+')


def norm_ann(a):  # [level, title, message, path, line] with the workspace path as <ws>
    return [a[0], a[1], WS.sub('<ws>', a[2])] + (a[3:] if a[3] else ['', 0])


def compare(fx, jobs, full, only):
    d = D.out_dir(fx); g = json.load(open(d + '/gh.json')); x = json.load(open(d + '/lh-gh.json')) if os.path.exists(d + '/lh-gh.json') else {'ann': {}, 'art': {}}
    ign = [re.compile(i) for i in D.GLOBAL_IGNORE + IGNORE + D.cfg(fx).get('ignore_markers', [])]
    diffs = []
    ap = full.get('log_dir', '') + '/artifacts'
    ha = sorted(urllib.parse.unquote(a) for wf in (os.listdir(ap) if os.path.isdir(ap) else []) for a in os.listdir(ap + '/' + wf)); gn = sorted({n.split('/', 1)[1] for n in x['art'] if not only or n.split('/')[0] in only})
    if ha != gn:
        diffs.append('ARTIFACTS gh=%s lci=%s' % (gn, ha))
    for k in sorted(set(g['jobs']) | set(jobs)):
        if only and k.split('/')[0] not in only:
            continue
        a, b = g['jobs'].get(k), jobs.get(k)
        if not a or not b:
            diffs.append('%s only %s' % (k, 'github' if a else 'lci')); continue
        if a['conclusion'] != b['conclusion']:
            diffs.append('%s CONCLUSION gh=%s lci=%s %s %s' % (k, a['conclusion'], b['conclusion'], b['reason'], b['error'][:200]))
        if b['cached']:
            diffs.append('(%s cached: %s)' % (k, b['reason'])); continue
        gs = [s for s in a['steps'] if not D.SKIP_GH_STEPS.match(s[0])]; ls = [s for s in b['steps'] if not D.SKIP_GH_STEPS.match(s[0] or '')]
        if [s[1] for s in gs] != [s[1] for s in ls]:
            diffs.append('%s STEPS %s' % (k, [(n[0][:60], n[1], m[1]) for n, m in zip(gs, ls) if n[1] != m[1]] if len(gs) == len(ls) else (gs, ls)))
        elif [s[0] for s in gs] != [s[0] for s in ls]:
            diffs.append('%s step names %s' % (k, [(p[0], q[0]) for p, q in zip(gs, ls) if p[0] != q[0]]))
        if a['exit_codes'] != b['exit_codes']:
            diffs.append('%s codes gh=%s lci=%s' % (k, a['exit_codes'], b['exit_codes']))
        for m in sorted(set(a['markers']) | set(b['markers'])):
            if not any(i.search(m) for i in ign) and a['markers'].get(m) != b['markers'].get(m):
                diffs.append('%s DIFF::%s\n      gh =%r\n      lci=%r' % (k, m, a['markers'].get(m), b['markers'].get(m)))
        ga = sorted(q for q in x['ann'].get(k, []) if not EXTRA.match(q[2])); ga = sorted(map(norm_ann, ga))
        la = sorted([q.get('level') or '', q.get('title') or '', q.get('message') or '', q.get('path') or q.get('file') or '', q.get('line') or q.get('start_line') or 0] for q in full['ann_by'].get(k, []) if not EXTRA.match(q.get('message') or '')); la = sorted(map(norm_ann, la))
        if x['ann'] and [q[2] for q in ga] != [q[2] for q in la] or [q[0:2] + q[3:] for q in ga if q[3]] != [q[0:2] + q[3:] for q in la if q[3]]:
            diffs.append('%s ANNOTATIONS\n      gh =%s\n      lci=%s' % (k, [q for q in ga if q not in la], [q for q in la if q not in ga]))
    return diffs


def lh_env():
    """clean_env plus private homes for Java, Gradle, .NET and the tool cache. LH_BASE: folder of this child."""
    b = os.environ['LH_BASE']; env = L.clean_env()
    jo = env.get('JAVA_TOOL_OPTIONS', '') + ' -Duser.home=' + env['HOME']
    env.update(LCI_TOOL_CACHE=b + '/tc', GRADLE_USER_HOME=b + '/gh', JAVA_TOOL_OPTIONS=jo.strip(), DOTNET_CLI_TELEMETRY_OPTOUT='1')
    if os.environ.get('LH_DOTNET'):  # a host dotnet, read only
        env['PATH'] = os.environ['LH_DOTNET'] + ':' + env['PATH']
    return env


def main_run(base, modes, wf):
    VAR = variants(base); fxs = [base + '-' + v for v in VAR]; metas = {f: D.meta(f) for f in fxs}
    env = lh_env(); wd = env['DIFFTEST_WORK']
    for mode in modes:
        w = '%s/%s-%s' % (wd, mode, base); tmp = '%s/t/%s%s' % (os.environ['LH_BASE'], mode, base[3:6])
        for p in (w, tmp):
            assert os.path.realpath(p) == p and '/dt/lh/' in p
            if os.path.exists(p):
                subprocess.run(['chmod', '-R', 'u+rwX', p]); shutil.rmtree(p)
        os.makedirs(tmp); os.makedirs(w); env['TMPDIR'] = tmp
        g = lambda *a: subprocess.run(['git', '-C', w, *a], check=True, env=env, capture_output=True, text=True).stdout.strip()
        br = 'fx/' + base; g('init', '-q', '-b', br); g('remote', 'add', 'origin', D.URL)
        sha = {}
        for f in fxs:
            g('fetch', '-q', '--no-tags', 'origin', metas[f]['sha'])
            tree = g('rev-parse', metas[f]['sha'] + '^{tree}')
            sha[f[-1]] = g('commit-tree', tree, '-m', 'variant ' + f[-1], *(['-p', list(sha.values())[-1]] if sha else []))
        seq = {'AC': [('a', []), ('c', [])], 'D': [('a', []), ('b', []), ('b', ['--failed']), ('a', ['--failed'])] + [(v, []) for v in VAR[2:]] + [('a', ['--failed']), ('a', [])], 'IC': [('a', []), ('b', []), ('c', []), ('a', [])], 'F': [('b', []), ('a', ['--failed']), ('c', []), ('a', ['--failed'])], 'FI': [('b', []), ('a', ['--failed'])]}.get(mode, [(v, []) for v in VAR])
        flags = {'I': ['--isolate', '--no-cache'], 'P': ['--isolate', '--parallel', '3', '--no-cache'], 'IC': ['--isolate', '--parallel', '3', '--actions-cache', 'persist'], 'H': ['--hosted', '--no-cache'], 'S': ['--no-cache'], 'FI': ['--isolate']}.get(mode, ['--actions-cache', 'persist'])
        if wf:
            seq = [q for q in seq if '--failed' not in q[1]]  # lci refuses --failed with --workflow
        for i, (v, extra) in enumerate(seq):
            fx = base + '-' + v; g('checkout', '-q', '-f', '-B', br, sha[v])
            cmd = [os.environ.get('LCI', 'lci'), 'run', '--json', '--os-policy', 'strict', *flags, *extra, *(['--workflow', wf] if wf else []), *D.cfg(fx).get('lci_args', [])]
            t0 = time.time()
            try:
                p = subprocess.run(cmd, cwd=w, env=env, capture_output=True, text=True, errors='replace', timeout=900)
            except subprocess.TimeoutExpired:
                print('==', base, mode, i, v, 'TIMEOUT'); continue
            try:
                e = json.loads(p.stdout); ld = e['result']['log_dir']; full = json.load(open(ld + '/result.json'))
            except Exception:
                print('==', base, mode, i, v, 'NO RESULT', p.stdout[-600:], p.stderr[-600:]); continue
            jobs = lci_norm(full, ld); by = {}
            for q in full.get('annotations') or []:
                key = q.get('job') or ''
                leg = q.get('leg')
                for job in full['jobs']:
                    if job['key'] == key:
                        legs = job.get('legs') or [{}]
                        n = legs[leg if isinstance(leg, int) and leg < len(legs) else 0].get('name', job['id']); key = key.split('/')[0] + '/' + n
                        break
                by.setdefault(key, []).append(q)
            full['ann_by'] = by
            diffs = compare(fx, jobs, full, ['%s.yml' % x for x in wf.split(',')] if wf else None)
            if '--failed' in extra:
                diffs = [q for q in diffs if 'only github' not in q]
            print('==', base, mode, i, v, ' '.join(extra), 'exit', p.returncode, '%ds' % (time.time() - t0), ld.split('/')[-1], 'DIFFS %d' % len([q for q in diffs if q[0] != '(']), 'gaps', len(full.get('gaps') or []), flush=True)
            for q in diffs + ['warn: ' + str(q)[:200] for q in (e['result'].get('warnings') or [])]:
                print('   ', q[:1800])
            json.dump({'jobs': jobs, 'ann': full.get('annotations'), 'ld': ld, 'diffs': diffs}, open('%s/lh-%s-%d.json' % (D.out_dir(fx), mode, i), 'w'), indent=1)


if __name__ == '__main__':
    a = sys.argv[2:]; wf = ''
    if '--wf' in a:
        i = a.index('--wf'); wf = a[i + 1]; del a[i:i + 2]
    if sys.argv[1] == 'gh':
        for b in a:
            for v in variants(b):
                gh_extra(b + '-' + v)
    else:
        main_run(a[0], a[1:], wf)
