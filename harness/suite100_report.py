#!/usr/bin/env python3
"""Compares and sums up the output of suite100.py (out/suite-100/) and prints JSON: suite100_report.py > summary.json

A test matches when the set of jobs, the conclusion of each job, the name and conclusion of each step, the exit codes of
run steps and each DIFF:: marker are equal to GitHub. Not counted, because only the form of the report differs:
  - the caller of a reusable workflow and a job with an empty matrix: lci lists them as a job, the API of GitHub does not
  - exit codes of tests whose steps are actions, or that fail by a workflow command: GitHub prints none or those of inner steps
  - the name of a step that prints a random value (artifact digest, host port, commit of the round)
"""
import collections, datetime, glob, json, math, os, re, statistics as st
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
O = os.path.join(ROOT, 'out', 'suite-100') + '/'
SUITE = json.load(open(ROOT + '/fixtures/suite-100/suite.json'))['tests']
HOOK = re.compile(r'^(Set up job|Complete job|Post .*|Initialize containers|Stop containers)$')
NOCODES = {'set-env-disabled', 'job-container'}
INFRA = re.compile(r'^(Node\.js 20 is deprecated|setup-java v4 is deprecated)')
T = lambda s: datetime.datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()
load = lambda n: json.load(open(O + n))


def name(s):
    return re.sub(r'localhost:\d*/|\b[0-9a-f]{64}\b|\b[0-9a-f]{40}\b', 'X', s or '')


def diff(t, gt, L):
    f, out = t['file'], []
    if t['expect'] == 'none':
        return [] if gt is None and f not in L['tests'] else ['ran on one side only']
    if t['expect'] == 'invalid':
        bad = [x for x in L['failures'] or [] if x.get('code') == 'config.workflow_invalid' and f in x.get('job', '')]
        return [] if gt['conclusion'] == 'failure' and not gt['jobs'] and bad else ['invalid file not refused on both sides']
    G, M = gt['jobs'], L['tests'].get(f, {'jobs': {}})['jobs']
    for k in sorted(set(G) | set(M)):
        a, c = G.get(k), M.get(k)
        if a is None and (any(x.startswith((k + ' / ', k + ' (')) and ' / ' in x for x in M) or t['slug'] == 'matrix-empty'):
            continue
        if not a or not c:
            out.append(f'job `{k}` only on {"GitHub" if a else "lci"}')
            continue
        if a['conclusion'] != c['conclusion']:
            out.append(f'job `{k}`: GitHub {a["conclusion"]}, lci {c["conclusion"]}')
        x = [[name(s[0]), s[1]] for s in a['steps'] if not HOOK.match(s[0])]
        y = [[name(s[0]), s[1]] for s in c['steps'] if not HOOK.match(s[0] or '')]
        if x != y:
            if len(x) != len(y):
                out.append(f'job `{k}`: {len(x)} steps on GitHub, {len(y)} in lci')
            out += [f'job `{k}` step: GitHub {p}, lci {q}' for p, q in zip(x, y) if p != q]
        if t['category'] != 'actions' and t['slug'] not in NOCODES and a['exit_codes'] != c['exit_codes']:
            out.append(f'job `{k}` exit codes: GitHub {a["exit_codes"]}, lci {c["exit_codes"]}')
        for m in sorted(set(a['markers']) | set(c['markers'])):
            p, q = a['markers'].get(m), c['markers'].get(m)
            if p != q:
                out.append(f'job `{k}` value `{m}`: GitHub {p!r}, lci {q!r}')
    return out


def gh_ann(gt):
    return collections.Counter(({'failure': 'error'}.get(a[0], a[0]), a[1]) for j in (gt or {'jobs': {}})['jobs'].values()
                               for a in j['annotations'] or [] if not INFRA.match(a[1]))


def main():
    gh = {int(re.search(r'r(\d+)', p).group(1)): json.load(open(p)) for p in sorted(glob.glob(O + 'gh-r*.json'))}
    res = {'github': {}, 'runs': {}, 'tests': {t['file']: dict(t) for t in SUITE}, 'fast': {}, 'each': {}}
    ref = gh[2]
    for r, g in gh.items():
        jobs = [j for t in g['tests'].values() for j in t['jobs'].values() if j['steps']]
        q = [T(j['started']) - T(j['created']) for j in jobs]
        e = [T(j['completed']) - T(j['started']) for j in jobs]
        res['github'][r] = {'sha': g['sha'], 'workflow_runs': len(g['tests']), 'jobs_run': len(jobs),
                            'wall_s': round(max(T(j['completed']) for j in jobs) - g['pushed'], 1),
                            'wall_without_sleepers_s': round(max(T(j['completed']) for f, t in g['tests'].items() if not re.search('matrix-failfast|step-timeout|job-timeout', f) for j in t['jobs'].values() if j['steps']) - g['pushed'], 1),
                            'queue_median_s': st.median(q), 'queue_max_s': max(q), 'exec_sum_s': sum(e), 'exec_median_s': st.median(e),
                            'minutes_rounded_up': sum(max(1, math.ceil(x / 60)) for x in e),
                            'run_wall_median_s': st.median(T(t['updated']) - T(t['created']) for t in g['tests'].values()),
                            'expected_ok': sum((g['tests'].get(t['file'], {'conclusion': 'none'})['conclusion']) ==
                                               {'invalid': 'failure'}.get(t['expect'], t['expect']) for t in SUITE),
                            'differs_from_round_2': [f for f in ref['tests'] if {k: [v[x] for x in ('conclusion', 'markers', 'exit_codes')] for k, v in g['tests'][f]['jobs'].items()}
                                                     != {k: [v[x] for x in ('conclusion', 'markers', 'exit_codes')] for k, v in ref['tests'][f]['jobs'].items()}]}
    for p in sorted(glob.glob(O + '*-*-r2.json')):
        m = re.match(r'(go|blood)-(hosted|iso\d+)-r2', os.path.basename(p))
        if not m:
            continue
        L, n = json.load(open(p)), m.group(1) + ' ' + m.group(2)
        d = {t['file']: diff(t, ref['tests'].get(t['file']), L) for t in SUITE}
        la = collections.defaultdict(collections.Counter)
        for a in L['annotations'] or []:
            la[a['job'].split('/')[0]][(a['level'], a['message'])] += 1
        ad = {}
        for t in SUITE:
            a, b = gh_ann(ref['tests'].get(t['file'])), la[t['file']]
            if a != b and t['expect'] != 'invalid':
                ad[t['file']] = {'github_only': [list(x) for x in a - b], 'lci_only': [list(x) for x in b - a]}
        legs = [j for t in L['tests'].values() for j in t['jobs'].values()]
        res['runs'][n] = {k: L[k] for k in ('wall', 'cpu', 'rss_kib', 'exit')}
        res['runs'][n].update(match=sum(not x for x in d.values()), diffs={k: v for k, v in d.items() if v}, annotations_differ=ad,
                              legs=len(legs), warnings=L['warnings'], gaps=L['gaps'],
                              match_by_category={c: f'{sum(not d[t["file"]] for t in SUITE if t["category"] == c)}/{sum(t["category"] == c for t in SUITE)}'
                                                 for c in dict.fromkeys(t['category'] for t in SUITE)})
    if os.path.exists(O + 'fast-r2.json'):
        by = collections.defaultdict(list)
        for x in load('fast-r2.json'):
            by[x['case'], x['side']].append(x)
        for (c, s), v in by.items():
            if c == 'cached':
                v = v[1:]  # the first run fills the cache
            res['fast'][c + ' ' + s] = {'n': len(v), 'wall': round(st.median(x['wall'] for x in v), 4), 'wall_min': min(x['wall'] for x in v), 'wall_max': max(x['wall'] for x in v),
                                        'cpu': round(st.median(x['cpu'] for x in v), 4), 'rss_mib': round(st.median(x['rss_kib'] for x in v) / 1024, 1),
                                        'conclusions': [x.get('conclusions') for x in v][-1], 'cached': [x.get('cached') for x in v][-1],
                                        'same_conclusions_each_time': all(x.get('conclusions') == v[0].get('conclusions') for x in v)}
    for s in ('go', 'blood'):
        if os.path.exists(O + s + '-each-iso-r2.json'):
            E = load(s + '-each-iso-r2.json')
            res['each'][s] = {'sum_s': round(sum(x['wall'] for x in E.values()), 1), 'median_s': st.median(x['wall'] for x in E.values())}
            for f, x in E.items():
                res['tests'][f][s + '_s'] = x['wall']
                e = diff(res['tests'][f], ref['tests'].get(f), x)
                res['tests'][f][s + '_alone'] = e
    for f, t in res['tests'].items():
        v = [g['tests'][f] for g in gh.values() if f in g['tests']]
        t['github'] = v[0]['conclusion'] if v else 'none'
        if v:
            t['github_s'] = st.median(T(x['updated']) - T(x['created']) for x in v)
            t['url'] = ref['tests'][f]['url']
    print(json.dumps(res, indent=1))


main()
