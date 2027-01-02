#!/usr/bin/env python3
"""GitHub Actions, the Go lci and the Blood lci on the same fixtures: python3 harness/three.py <sha> <prefix> <dir of dt.py> [<dir of dt.py with other settings>] [--fetch]

The fixtures of the prefix were pushed as one commit, each workflow at the root of the repository. --fetch
reads the runs of that commit to out/three/<sha>.json. dt.py (lci, blood/difftest) makes the other two sides.
Prints one line per fixture, and every value that is not the same on all sides.
"""
import json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import linux_host as L  # noqa: E402
D = L.D
args = [a for a in sys.argv[1:] if a != '--fetch']
sha, prefix, sides = args[0], args[1], args[2:]
store = os.path.join(D.ROOT, 'out', 'three', sha + '.json')
# What differs between two runs of one tool: ids in the name of a step, the temporary folder.
IDS = [(re.compile(a), b) for a, b in ((r"\[ -n '\d+' \]", "[ -n 'ID' ]"), (r'n27-\d+-1-', 'n27-RUN-1-'), (r'docker exec [0-9a-f]{64} ', 'docker exec ID '),
                                       (r'/home/runner/work/_temp|/tmp/lci-[\w-]+/(lci-)?temp-\d+', 'TEMP'))]
# GitHub writes the exit code of a step to its log only for run: steps, and lci reports it for actions too.
NO_CODES = {'n27-composite', 'n27-js-action', 'n27-docker-action'}
SKIP = re.compile(r'^(Set up job|Complete job|Set up runner|Initialize containers|Stop containers|Build .*|Pull .*)$')


def fetch():
    runs = D.api(f'repos/{D.REPO}/actions/runs?head_sha={sha}&per_page=100')['workflow_runs']
    res = {}
    for r in runs:
        assert r['status'] == 'completed', r['path']
        name = os.path.basename(r['path'])[:-4]
        o = res[name] = {'conclusion': r['conclusion'], 'url': r['html_url'], 'jobs': {}, 'start': r['run_started_at'], 'end': r['updated_at'], 'event': r['event']}
        for j in D.api(f'repos/{D.REPO}/actions/runs/{r["id"]}/jobs?per_page=100')['jobs']:
            log = ''
            if j['conclusion'] != 'skipped':
                log = D.sh(['gh', 'api', f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs'])
            marks, codes = {}, []
            for line in log.splitlines():
                line = D.TS.sub('', line.rstrip('\r'))
                m, e = D.MARK.match(line), D.EXIT.search(line)
                if m:
                    marks[m[1]] = m[2]
                if e:
                    codes.append(int(e[1]))
            o['jobs'][j['name']] = {'conclusion': j['conclusion'], 'steps': [[s['name'], s['conclusion']] for s in j.get('steps') or []],
                                    'markers': marks, 'exit_codes': codes, 'start': j['started_at'], 'end': j['completed_at'], 'log': log}
        print('fetched', name, o['conclusion'], len(o['jobs']), flush=True)
    os.makedirs(os.path.dirname(store), exist_ok=True)
    json.dump(res, open(store, 'w'), indent=1)


def plain(s):
    for a, b in IDS:
        s = a.sub(b, s or '')
    return s


def facts(jobs, name):
    """What a user sees of a run: the result of each job and step, the exit codes and the printed values."""
    o = {}
    for k, j in jobs.items():
        o[k, 'conclusion'] = j['conclusion']
        if j['conclusion'] == 'skipped':
            continue
        if name not in NO_CODES:
            o[k, 'exit codes'] = j['exit_codes']
        steps = [(plain(s[0]), s[1]) for s in j['steps'] if not SKIP.match(s[0] or '') and not (s[0] or '').startswith('Post ')]
        o[k, 'step results'] = [s[1] for s in steps]
        for i, s in enumerate(steps):
            o[k, f'step title {i + 1}'] = s[0]
        for m, v in j['markers'].items():
            if (name, m) == ('n27-contexts', 'repo'):  # dt.py makes a repository without origin/HEAD; a clone has the default branch
                continue
            o[k, 'value ' + m] = plain(v)
    return o


def local(d, name, side):
    r = json.load(open(os.path.join(d, name, side + '.json')))
    return r, {k.split('/', 1)[1]: v for k, v in r['jobs'].items()}


def main():
    if '--fetch' in sys.argv:
        fetch()
    gh = json.load(open(store))
    names = sorted(n for n in os.listdir(os.path.join(D.ROOT, 'fixtures')) if n.startswith(prefix))
    total = {}
    for name in names:
        g = gh[name]
        cols, rows = [], {}
        for d in sides:
            for side in ('go', 'blood'):
                col = side + ('' if d == sides[0] else ' configured')
                r, jobs = local(d, name, side)
                if not g['jobs']:
                    same, n, bad = str((r['error'] or {}).get('code')).startswith('config.'), 1, []
                    if not same:
                        bad = [(('', 'rejected'), True, r['error'])]
                else:
                    a, b = facts(g['jobs'], name), facts(jobs, name)
                    # the line of a called workflow itself is not a job on GitHub
                    for k in [k for k in b if k[0] not in g['jobs'] and any(x.startswith((k[0] + ' / ', k[0] + ' (')) for x in g['jobs'])]:
                        del b[k]
                    keys = sorted(set(a) | set(b))
                    n, bad = len(keys), [(k, a.get(k), b.get(k)) for k in keys if a.get(k) != b.get(k)]
                t = total.setdefault(col, [0, 0, 0, 0])
                t[0] += n - len(bad); t[1] += n; t[2] += not bad; t[3] += 1
                cols.append(f'{col} {n - len(bad)}/{n}')
                for k, x, y in bad:
                    rows.setdefault(k, {'github': x})[col] = y
        print(name, '|', g['conclusion'], '|', ' | '.join(cols))
        for k, v in rows.items():
            print('   ', k[0], '>', k[1])
            for c, x in v.items():
                print('       ', c.ljust(16), json.dumps(x, ensure_ascii=False)[:600])
    for c, t in total.items():
        print(f'{c}: {t[0]} of {t[1]} facts, {t[2]} of {t[3]} workflows the same as on GitHub')


main()
