#!/usr/bin/env python3
"""Compare the text of step logs: GitHub job log against lci step log.
pr_cmp.py <fixture> [-v] [-r] [key...]   -r: raw lci commands (no canonical ::cmd:: -> ##[cmd])
Each probe prints a line '@@<key>' first; the body is what follows, to the next '@@', step header or end of the step log.
"""
import json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'harness'))
import difftest as D
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{7}Z ?')


def split(lines, stop):
    out, cur = {}, None
    for l in lines:
        m = re.match(r'^\ufeff?@@([\w.\-]+)$', l)
        if m:
            k = m.group(1)
            while k in out:
                k += "'"
            cur = out[k] = []
        elif cur is not None:
            if stop(l):
                cur = None
            else:
                cur.append(l)
    return out


def gh_logs(name):
    m = D.meta(name)
    d = D.out_dir(name)
    runs = json.loads(D.sh(['gh', 'api', f'repos/{D.REPO}/actions/runs?head_sha={m["sha"]}&per_page=100']))['workflow_runs']
    for r in runs:
        jobs = json.loads(D.sh(['gh', 'api', f'repos/{D.REPO}/actions/runs/{r["id"]}/jobs?per_page=100']))['jobs']
        for j in jobs:
            p = os.path.join(d, f'raw-{j["id"]}.log')
            if not os.path.exists(p):
                q = subprocess.run(['gh', 'api', f'repos/{D.REPO}/actions/jobs/{j["id"]}/logs'], capture_output=True)
                open(p, 'wb').write(q.stdout)
            yield r['path'].split('/')[-1] + '/' + j['name'], p, r['html_url']


def lci_logs(name):
    r = json.load(open(os.path.join(D.out_dir(name), 'linux.json')))
    base = os.path.join(r['work'], '.git', 'lci', 'runs')
    run = os.path.join(base, sorted(os.listdir(base))[-1])
    res = json.load(open(os.path.join(run, 'result.json')))
    for j in res['jobs']:
        for l in j.get('legs') or []:
            yield j['key'].split('/')[0] + '/' + l['name'], [(s, os.path.join(run, s['log'])) for s in l.get('steps') or [] if s.get('log')]


def canon(l):
    m = re.match(r'^\s*::(\w[\w-]*)( [^:]*(?::(?!:)[^:]*)*)?::(.*)$', l, re.S)
    if m and m.group(1).lower() in ('error', 'warning', 'notice', 'group', 'endgroup'):
        n = m.group(1).lower()
        return [x for x in ('##[' + n + ']' + m.group(3).replace('%0D', '\r').replace('%0A', '\n').replace('%25', '%')).split('\n')]
    return [l]


def main():
    a = [x for x in sys.argv[2:] if not x.startswith('-')]
    v, raw = '-v' in sys.argv, '-r' in sys.argv
    name = sys.argv[1]
    G, L = {}, {}
    for job, p, url in gh_logs(name):
        t = open(p, 'rb').read().decode('utf-8', 'replace').split('\n')
        G[job] = split([TS.sub('', x) for x in t], lambda l: l.startswith('##[group]Run ') or l.startswith('Post job cleanup.') or l == 'Cleaning up orphan processes')
        print(job, url)
    for job, steps in lci_logs(name):
        d = L.setdefault(job, {})
        for s, p in steps:
            t = open(p, 'rb').read().decode('utf-8', 'surrogateescape')
            t = t[:-1].split('\n') if t.endswith('\n') else t.split('\n')
            if not raw:
                t = [y for x in t for y in canon(x)]
            for k, b in split(t, lambda l: False).items():
                while k in d:
                    k += "'"
                d[k] = b
    for job in sorted(set(G) | set(L)):
        g, l = G.get(job, {}), L.get(job, {})
        for k in list(dict.fromkeys(list(g) + list(l))):
            if a and k not in a:
                continue
            x, y = g.get(k), l.get(k)
            if x is not None and k == list(g)[-1] and x and x[-1] == '':
                x = x[:-1]
            if x == y:
                print('  same', job, k, len(x)) if v else None
                continue
            print('--- DIFF', job, k, 'gh', None if x is None else len(x), 'lci', None if y is None else len(y), 'same-set' if x and y and sorted(x) == sorted(y) else '')
            cut = lambda s: repr(s if len(s) < 230 else s[:100] + f'...[{len(s)}]...' + s[-60:])
            import difflib
            n = 0
            for d in difflib.unified_diff(x or [], y or [], 'gh', 'lci', lineterm='', n=1) if len(x or []) < 3000 else []:
                print('   ', d[0] + cut(d[1:]) if d[0] in '+- ' else d)
                n += 1
                if n > 60:
                    print('    ...')
                    break


if __name__ == '__main__':
    main()
