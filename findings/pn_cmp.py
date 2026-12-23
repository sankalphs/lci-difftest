"""Compare every observable of a fixture run (after harness/linux_host.py all <fx>): run conclusion, job list and results, step names and
results, ordered DIFF:: lines, annotation counts.   python3 findings/pn_cmp.py <fixture>... [-v]   Known issues are normalized: search KNOWN."""
import collections, glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = 'sankalphs/lci-difftest'
TS = re.compile(r'^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ')
HIDE = re.compile(r'^(Set up job|Complete job|Set up runner|Wait for all background steps|Post Run actions/checkout@v\d|Post Checkout)$')   # KNOWN pb14


CTL = collections.Counter()


def lines(text, ts):
    out = []
    for ln in text.splitlines():
        ln = ln.rstrip('\r')
        if ts:
            ln = TS.sub('', ln)
        if ln.startswith('DIFF::'):
            k, _, v = ln[6:].partition('=')
            v = re.sub(r'"artifact-(id|digest|url)": "[^"]*"', r'"artifact-\1": "X"', v)
            v = re.sub(r'"download-path": "[^"]*"', '"download-path": "X"', v)
            out.append((k, v))
    return out


def norm(n):
    n = {'Wait for parallel steps': 'Parallel group'}.get(n, n) or ''      # KNOWN pb14
    n = re.sub(r'DIFF::(\S+)=ran (success|failure|cancelled)? ?', r'DIFF::\1=ran ', n)      # filed: job.status in a default step name
    n = re.sub(r'=ran \$\{\{ job.status \}\}', '=ran ', n)
    n = re.sub(r'\$\{\{.*?\}\}', '<expr>', n).rstrip()       # unevaluated name of a skipped matrix job; trailing blank
    return re.sub(r'^(Post )?Run (\S+/lci-difftest|\.)/\.github/actions/(\w+)(@[0-9a-f]{40})?', r'\1Run ./.github/actions/\3', n)      # $/ step name


def js(v):
    """toJSON values as objects (key order is compared apart: class jsonorder); a skipped background step is dropped (KNOWN pb5)."""
    if '{' not in v:
        return v
    out, i, dec = [], 0, json.JSONDecoder()
    while i < len(v):
        if v[i] == '{':
            try:
                o, j = dec.raw_decode(v[i:])
            except ValueError:
                return v
            if isinstance(o, dict):
                for k in [k for k, w in o.items() if re.match(r'bg\d+[a-d]$', k) and isinstance(w, dict) and w.get('outcome') == 'skipped']:
                    del o[k]
                for k in [k for k in o if re.match(r'(Parallel group|Wait for all|Wait|Cancel|join \d+|stop \d+)( \d+)?$', k)]:      # F1: control steps
                    CTL[k] += 1
                    del o[k]
            out.append(json.dumps(o, sort_keys=True))
            i += j
        else:
            out.append(v[i])
            i += 1
    return ''.join(out)


def lci_side(work):
    f = max(glob.glob(work + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
    d = json.load(open(f))
    res = {}
    ann = collections.Counter((a['job'], a['leg']) for a in d.get('annotations') or [])
    for job in d['jobs']:
        wf = job['key'].split('/')[0]
        legs = job.get('legs') or []
        if not legs:
            res[wf + '/' + (job.get('name') or job['id'])] = {'c': job['status'], 'why': job.get('reason', ''), 'steps': [], 'm': [], 'ann': 0}
        for i, leg in enumerate(legs):
            st, m = [], []
            for s in leg.get('steps') or []:
                st.append([norm(s.get('name')), s.get('conclusion') or s.get('status')])
                p = os.path.join(os.path.dirname(f), s.get('log') or '')
                if s.get('log') and os.path.isfile(p):
                    m += lines(open(p, encoding='utf-8', errors='replace').read(), False)
            n = wf + '/' + leg.get('name', job['id'])
            while n in res:
                n += ' (dup)'
            res[n] = {'c': leg.get('status'), 'why': leg.get('reason', '') + ' ' + leg.get('error', ''), 'steps': st, 'm': m,
                      'ann': ann[(job['key'], leg.get('index', i))] + (ann[(job['id'], leg.get('index', i))] if job['id'] != job['key'] else 0)}
    return res, d


def jdiff(a, b):
    i = a.find('{') if a else -1
    try:
        A, B = json.loads(a[i:]), json.loads(b[b.find('{'):])
    except (ValueError, TypeError, AttributeError):
        return None
    ks = [k for k in list(A) + [k for k in B if k not in A] if A.get(k) != B.get(k)]
    return a[:i], {k: A.get(k) for k in ks}, {k: B.get(k) for k in ks}


def main(fx, verbose):
    d = os.path.join(ROOT, 'out', fx)
    g, l = json.load(open(d + '/gh.json')), json.load(open(d + '/linux.json'))
    sha = json.load(open(d + '/meta.json'))['sha']
    cf = d + '/counts.json'
    if not os.path.exists(cf):
        out = subprocess.run(['gh', 'api', '--paginate', f'repos/{REPO}/commits/{sha}/check-runs?per_page=100', '--jq',
                              '.check_runs[] | "\\(.id) \\(.output.annotations_count)"'], capture_output=True, text=True).stdout
        json.dump(dict(x.split() for x in out.splitlines()), open(cf, 'w'))
    cnt = json.load(open(cf))
    L, raw = lci_side(l['work'])
    S = collections.Counter()
    out = []
    ST = {'passed': 'success', 'ok': 'success', 'failed': 'failure'}
    byrun = collections.defaultdict(list)
    for k, v in g['jobs'].items():
        byrun[k.split('/')[0]].append(v['conclusion'])
    for r in g['runs']:
        wf = os.path.basename(r['path'])
        S['workflows'] += 1
        if not byrun.get(wf):
            out.append(('nojobs', wf, r['conclusion'], '', r['url']))
    G = {norm(k): v for k, v in g['jobs'].items()}
    L = {norm(k): v for k, v in L.items()}
    for k in [k for k in G if '<expr>' in k and k not in L]:      # filed pn: the name of a skipped job is not evaluated on GitHub
        q = [m for m in L if m not in G and re.fullmatch(re.escape(k).replace('<expr>', '.*'), m)]
        if len(q) == 1:
            L[k] = L.pop(q[0])
            S['skipped names'] += 1
    for k in [k for k in L if k not in G and L[k]['why'].startswith('skip:')]:      # a call that is skipped: one row on GitHub
        if k.rsplit(' / ', 1)[0] in G and ' / ' in k:
            del L[k]
            S['skipped callee rows'] += 1
    for k in sorted(set(G) | set(L)):
        a, b = G.get(k), L.get(k)
        if a is None and not b['steps'] and any(q.startswith((k + ' / ', k + ' (')) for q in G):
            S['caller rows'] += 1
            continue
        if a is None or b is None:
            out.append(('joblist', k, 'GitHub ' + (a['conclusion'] if a else 'none'), 'lci ' + (b['c'] + ' ' + b['why'] if b else 'none'), a['url'] if a else ''))
            continue
        lf = f"{d}/gh-{a['url'].split('/')[-1]}.log"
        if os.path.exists(lf) and re.search(r"background step '.*' has timed out after 0 minutes", open(lf, encoding='utf-8').read()):
            S['github cancel race'] += 1      # GitHub sometimes gives outcome failure for a step that `cancel:` stops
            continue
        S['jobs'] += 1
        n0 = len(out)
        jid = a['url'].split('/')[-1]
        c = ST.get(b['c'], b['c'])
        if a['conclusion'] != c:
            out.append(('job', k, a['conclusion'], c + ' ' + b['why'], a['url']))
        gs = [[norm(n), r] for n, r in a['steps'] if not HIDE.match(n)]
        ls = [[n, ST.get(r, r)] for n, r in b['steps'] if not HIDE.match(n or '') and n != 'Run actions/checkout@v5 (post)']
        S['steps'] += len(gs)
        cp = re.compile(r'Post .*(actions/c[\dq]|use s\d|use i\d)')      # filed pn: empty "Post Run <composite>" step
        while len(gs) > len(ls) and any(cp.match(q[0]) and q not in ls for q in gs):
            gs.remove(next(q for q in reversed(gs) if cp.match(q[0]) and q not in ls))
            S['empty posts'] += 1
        for q in range(max(len(gs), len(ls))):
            x, y = gs[q] if q < len(gs) else None, ls[q] if q < len(ls) else None
            if x != y:
                out.append(('stepres' if x and y and x[0] == y[0] else 'step', k, x, y, a['url']))
                if not (x and y and x[0] == y[0]):
                    break
        f = f'{d}/gh-{jid}.log'
        gm = lines(open(f, encoding='utf-8').read(), True) if os.path.exists(f) else []
        lm = b['m']
        S['markers'] += len(gm)
        gr, lr = dict(gm), dict(lm)
        gm, lm = [(q, js(v)) for q, v in gm], [(q, js(v)) for q, v in lm]
        S['jsonorder'] += sum(1 for q, v in gm if '{' in v and q in lr and gr[q] != lr[q] and (q, v) in lm)
        if gm != lm:
            if sorted(gm) == sorted(lm):
                if any(x[0].startswith('bg') for x in gm):
                    S['order-bg'] += 1
                else:
                    out.append(('order', k, [x[0] for x in gm], [x[0] for x in lm], a['url']))
            else:
                only_g, only_l = collections.Counter(gm) - collections.Counter(lm), collections.Counter(lm) - collections.Counter(gm)
                for x in only_g.elements():
                    y = next((v for v in only_l if v[0] == x[0]), None)
                    if y:
                        only_l[y] -= 1
                        only_l += collections.Counter()
                    out.append(('marker', k, x[0] + ' = ' + x[1], y[1] if y else None, a['url']))
                for y in only_l.elements():
                    out.append(('marker', k, None, y[0] + ' = ' + y[1], a['url']))
        if jid in cnt and int(cnt[jid]) != b['ann']:
            out.append(('ann', k, cnt[jid], b['ann'], a['url']))
        S['jobs same'] += len(out) == n0
    print('##', fx, dict(S), dict(collections.Counter(o[0] for o in out)), 'lci error', str(l.get('error'))[:300])
    print('control entries', dict(CTL))
    for o in out:
        if o[0] == 'ann' and not verbose:
            continue
        print('*', o[0], o[1], o[4].replace('https://github.com/sankalphs/lci-difftest/actions/', ''))
        a, b = o[2], o[3]
        q = jdiff(a, b) if o[0] == 'marker' else None
        if q:
            print('    G', q[0], json.dumps(q[1])[:700])
            print('    L', json.dumps(q[2])[:700])
            continue
        if isinstance(a, str) and isinstance(b, str) and len(a) > 200:
            i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), 0)
            a, b = a[:30] + ' ... ' + a[max(0, i - 80):i + 120], '... ' + b[max(0, i - 80):i + 120]
        print('    G', a)
        print('    L', b)


if __name__ == '__main__':
    v = '-v' in sys.argv
    for fx in [a for a in sys.argv[1:] if a != '-v']:
        main(fx, v)
