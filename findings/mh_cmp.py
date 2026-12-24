"""MH: compare fixtures of mh_gen.py with GitHub, all together: differences are grouped by marker (or step) and each group is tied to the
feature values of its rows.   python3 findings/mh_cmp.py <rows.json> <fixture>... [--mode name] [-v]
--mode: the result that mh_modes.py wrote (out/<fx>/mode-<name>.json); default: the harness run. Known differences: nu_cmp.py and pn_cmp.py."""
import collections, glob, itertools, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nu_cmp as N
import importlib
M = importlib.import_module('mh_gen2' if '-b' in ' '.join(sys.argv[1:2]) or '-c' in ' '.join(sys.argv[1:2]) else 'mh_gen')
import o_annot_cmp as O
P = N.P
NOISE = re.compile(r'^(The template is not valid|An error occurred trying to start process|Node.js 20 is|ubuntu-latest )')      # filed


def js(v):
    v = re.sub(r'(mh-\d\d-)\d{6,}', r'\1RUN', v)
    if '{|' in v:
        v = v.replace('|', ' ')
    v = P.js(v)
    return re.sub(r'"[0-9a-f]{32}": \{"conclusion": "success", "outcome": "success", "outputs": \{\}\}(, )?', '', v)      # nu4


def side(f):
    """like pn_cmp.lci_side, for one result.json"""
    d = json.load(open(f))
    res = {}
    ann = collections.defaultdict(list)
    for a in d.get('annotations') or []:
        ann[(a['job'], a['leg'])].append(a)
    for job in d['jobs']:
        wf = job['key'].split('/')[0]
        legs = job.get('legs') or []
        if not legs:
            res[wf + '/' + (job.get('name') or job['id'])] = {'c': job['status'], 'why': job.get('reason', ''), 'steps': [], 'm': [], 'ann': [], 'cached': 'cached' in (job.get('reason') or '')}
        for i, leg in enumerate(legs):
            st, m = [], []
            for s in leg.get('steps') or []:
                st.append([P.norm(s.get('name')), s.get('conclusion') or s.get('status')])
                p = os.path.join(os.path.dirname(f), s.get('log') or '')
                if s.get('log') and os.path.isfile(p):
                    m += P.lines(open(p, encoding='utf-8', errors='replace').read(), False)
            n = wf + '/' + leg.get('name', job['id'])
            while n in res:
                n += ' (dup)'
            res[n] = {'c': leg.get('status'), 'why': leg.get('reason', '') + ' ' + leg.get('error', ''), 'steps': st, 'm': m, 'ann': ann[(job['key'], leg.get('index', i))], 'cached': 'cached' in (leg.get('reason') or '')}
    for k in [k for k, v in res.items() if not v['steps'] and not v['why'].startswith('skip:') and any(q != k and q.startswith(k.rstrip() + ' ') for q in res)]:
        del res[k]
    return res, d


def r_ann(r, jn):
    return jn == 'main' and r['ann'] in ('file', 'matcher')


def sq(s):
    return re.sub(r'\s+', ' ', s)


ST = {'passed': 'success', 'ok': 'success', 'failed': 'failure'}


def compare(fx, mode, out, S, seen, rows):
    d = os.path.join(P.ROOT, 'out', fx)
    g = json.load(open(d + '/gh.json'))
    if mode:
        f = json.load(open(f'{d}/mode-{mode}.json'))['result']
    else:
        w = json.load(open(d + '/linux.json'))
        if w.get('error') and (w['error'] or {}).get('code') != 'run.job_failed':
            print('LCI ERROR', fx, w['error'])
        f = max(glob.glob(w['work'] + '/.git/lci/runs/*/result.json'), key=os.path.getmtime)
    L, raw = side(f)
    cf = d + '/counts.json'
    if not os.path.exists(cf):
        sha = json.load(open(d + '/meta.json'))['sha']
        o = subprocess.run(['gh', 'api', '--paginate', f'repos/{P.REPO}/commits/{sha}/check-runs?per_page=100', '--jq', '.check_runs[] | "\\(.id) \\(.output.annotations_count)"'], capture_output=True, text=True).stdout
        json.dump(dict(x.split() for x in o.splitlines()), open(cf, 'w'))
    cnt = json.load(open(cf))
    af = d + '/ann.json'
    AN = json.load(open(af)) if os.path.exists(af) else {}
    G = {sq(P.norm(k)): v for k, v in g['jobs'].items()}
    L = {sq(P.norm(k)): v for k, v in L.items()}
    row = lambda k: int(k[1:3])
    for r in g['runs']:
        S['workflows'] += 1
        if not any(k.startswith(os.path.basename(r['path'])) for k in G):
            out.append((row(os.path.basename(r['path'])), 'nojobs', '', r['conclusion'], '', r['url']))
    for k in [k for k in G if ('<expr>' in k or '${{' in k) and k not in L]:
        q = [m for m in L if m not in G and re.fullmatch(re.escape(k).replace('<expr>', '.*'), m)]
        if len(q) == 1:
            L[k] = L.pop(q[0])
    for k in [k for k in L if k.endswith('(dup)') and k not in G]:      # gh.json holds one job for equal names
        S['equal names'] += 1
        b0 = re.sub(r'( ?\(dup\))+$', '', k)
        g0 = G.get(b0)
        if g0 and L.get(b0):
            jf = f"{d}/gh-{g0['url'].split('/')[-1]}.log"
            gm = collections.Counter((q, js(v)) for q, v in P.lines(open(jf, encoding='utf-8').read(), True)) if os.path.exists(jf) else {}
            dist = lambda w: sum((gm - collections.Counter((q, js(v)) for q, v in w['m'])).values()) if gm else 0
            if dist(L[k]) < dist(L[b0]):
                L[b0] = L[k]
        del L[k]
    for k in [k for k in L if k not in G and L[k]['why'].startswith('skip:') and k.rsplit(' / ', 1)[0] in G]:
        del L[k]
    for k in [k for k in G if k not in L]:      # filed pg1: values of a called matrix job with a plain name
        q = re.sub(r' \([^()]*\)$', '', k)
        if q in L and L[q]['steps']:
            L[k] = L[q]
            S['pg1 names'] += 1
    for k in [k for k in L if k not in G and any(re.sub(r' \([^()]*\)$', '', q) == k for q in G)]:
        del L[k]
    mh1 = set()
    for k, a in G.items():
        jf = f"{d}/gh-{a['url'].split('/')[-1]}.log"
        q = rows[row(k)]
        if q['cont'] != 'none' and 'gate' not in q and '/ main' in k.replace('/main', '/ main') and ('sub' in (q['jwd'], q['wwd']) or q['jwd'] == 'expr' or q['rwd'] in ('rel', 'made')) or os.path.exists(jf) and 'daemon: No such container: ' in open(jf, encoding='utf-8').read():
            mh1.add(row(k))
            out.append((row(k), 'mh1 working directory with a blank in a container', k, a['conclusion'], L[k]['c'] if k in L else None, a['url']))
    pv1 = {row(k) for k, b in L.items() if any('sh: command not found' == q['message'] or 'not on PATH in the j' in q['message'] for q in b['ann'])}
    if mode and 'iso' in mode and pv1:
        print('pv1 rows left out', sorted(pv1))
        mh1 |= pv1
    for k in sorted(set(G) | set(L)):
        a, b = G.get(k), L.get(k)
        n = row(k)
        jn = 'fan' if '/fan' in k else 'post' if '/post' in k else 'main' if not re.search(r'(/|/ )(top|pre|skip|bad)$', k) else 'aux'
        if n in mh1 or a is None and not b['steps'] and any(q.startswith((k + ' / ', k + ' (')) for q in G):
            continue
        if a is None or b is None:
            out.append((n, 'joblist ' + jn, k, a['conclusion'] if a else None, b and b['c'] + ' ' + b['why'], a['url'] if a else ''))
            continue
        S['jobs'] += 1
        url = a['url']
        c = ST.get(b['c'], b['c'])
        n0 = len(out)
        if a['conclusion'] != c:
            out.append((n, 'job result ' + jn, k, a['conclusion'], c + ' ' + b['why'], url))
        if b['cached']:
            S['cached'] += 1
            continue
        gs = [[sq(P.norm(q)), r] for q, r in a['steps'] if not P.HIDE.match(q)]
        ls = [[sq(q or ''), ST.get(r, r)] for q, r in b['steps'] if not P.HIDE.match(q or '')]
        S['steps'] += len(gs)
        if mode is None or 'iso' not in mode:
            gs = [q for q in gs if q[0] != 'Post checkout 2']
        gs, ls = [[q for q in z if not re.match(r'Post (checkout|checkout 2|setup|upload|cache)$', q[0])] for z in (gs, ls)]      # rows of shimmed actions
        cp = re.compile(r'Post (Run )?(comp |\./\.github/actions/mh(comp|nest))')
        gs = [q for q in gs if not re.match(r'(Pull|Build) (alpine|\S*mhdock|.*Dockerfile)', q[0])]      # GitHub lists the image pulls (pu3)
        gs = [q for q in gs if not (cp.match(q[0]) and q not in ls)]
        for q in range(max(len(gs), len(ls))):
            u, v = gs[q] if q < len(gs) else None, ls[q] if q < len(ls) else None
            if u != v:
                same = u and v and u[0] == v[0]
                out.append((n, 'step ' + ('result ' if same else 'list ') + str((u or v)[0])[:40], k, u, v, url))
                if not same:
                    break
        out[n0:] = [o for o in out[n0:] if not (o[1] == 'step result checkout 2' and o[4][1] == 'skipped' and not (mode and 'iso' in mode))]      # by design: path in the shared workspace
        jf = f"{d}/gh-{url.split('/')[-1]}.log"
        gm = P.lines(open(jf, encoding='utf-8').read(), True) if os.path.exists(jf) else []
        S['markers'] += len(gm)
        for q, _ in gm:
            seen[n].add(q.split('.')[0])
        gm, lm = [(q, js(v)) for q, v in gm], [(q, js(v)) for q, v in b['m']]
        if mode is None or 'iso' not in mode:      # by design in the shared workspace (ADR 0040)
            gm, lm = [[q for q in z if q[0] not in ('co2.s', 'co.ls', 'co.n')] for z in (gm, lm)]
        if rows[n]['cout'] == 'json' and rows[n]['call'] != 'none':      # key order of toJSON (ADR 0117)
            gm, lm = [[(q, re.sub(r'"o2": "\{.*?\\n\}"', '"o2": "X"', v) if q == 'post.n' else v) for q, v in z] for z in (gm, lm)]
        nb = lambda z: [q for q in z if not q[0].startswith(('bg.', 'node.'))]
        if gm != lm:
            if sorted(gm) == sorted(lm):
                if nb(gm) != nb(lm):
                    out.append((n, 'order', k, [q[0] for q in gm], [q[0] for q in lm], url))
            else:
                og, ol = collections.Counter(gm) - collections.Counter(lm), collections.Counter(lm) - collections.Counter(gm)
                for q in og.elements():
                    y = next((v for v in ol if v[0] == q[0]), None)
                    if y:
                        ol[y] -= 1
                        ol += collections.Counter()
                    out.append((n, 'marker ' + q[0], k, q[1], y and y[1], url))
                for y in ol.elements():
                    out.append((n, 'marker ' + y[0], k, None, y[1], url))
        jid = url.split('/')[-1]
        if jid in cnt and int(cnt[jid]) != len(b['ann']) or r_ann(rows[n], jn):
            if jid not in AN:
                AN[jid] = [list(q) for q in O.gh_ann(jid)]
            ga = [sq(' | '.join(map(str, q))) for q in AN[jid] if not NOISE.match(q[1])]
            la = []
            for q in b['ann']:
                line, col = q.get('line', 0), q.get('col', 0)
                if not NOISE.match(q['message']) and not O.NOISE.match(q['message']):
                    la.append(sq(' | '.join(map(str, (q['level'], q['message'], q.get('title', ''), q.get('file', ''), line, q.get('end_line', 0) or line, col, q.get('end_column', 0) or col)))))
            cg, cl = collections.Counter(ga) - collections.Counter(la), collections.Counter(la) - collections.Counter(ga)
            cl = list(cl.elements())
            for q in cg.elements():
                y = next((t for t in cl if t.split(' | ')[:2] == q.split(' | ')[:2]), None)
                if y:
                    cl.remove(y)
                    if rows[n]['cont'] != 'none' and q.endswith('| | | 0 | 0 | 0 | 0'):      # ph6: no git in the container
                        S['ph6'] += 1
                        continue
                out.append((n, 'annotation ' + re.sub(r'\d+', 'N', q)[:60], k, q, y, url))
            for q in cl:
                out.append((n, 'annotation+ ' + re.sub(r'\d+', 'N', q)[:60], k, None, q, url))
        S['jobs same'] += len(out) == n0
    json.dump(AN, open(af, 'w'))


def why(rows, bad, every):
    """feature values (one or two) that hold in all rows of `bad` and in few others"""
    good = every - bad
    feat = lambda n: {(f, rows[n][f]) for f in M.NAMES if M.live(rows[n], f)}
    A = set.intersection(*[feat(n) for n in bad])
    one = sorted((sum(a in feat(n) for n in good), a) for a in A)
    txt = [f'{a[0]}={a[1]} (+{c})' for c, a in one[:4]]
    if one and one[0][0] == 0:
        return txt
    two = sorted((sum(a in feat(n) and b in feat(n) for n in good), a, b) for a, b in itertools.combinations(sorted(A), 2))
    return txt + [f'{a[0]}={a[1]} & {b[0]}={b[1]} (+{c})' for c, a, b in two[:5]]


if __name__ == '__main__':
    a = sys.argv[1:]
    v = '-v' in a
    mode = a[a.index('--mode') + 1] if '--mode' in a else None
    rows = json.load(open(a[0]))
    fxs = [q for q in a[1:] if q.startswith('mh-') and q != mode]
    out, S, seen = [], collections.Counter(), collections.defaultdict(set)
    for fx in fxs:
        compare(fx, mode, out, S, seen, rows)
    every = set(seen)
    print('##', mode or 'harness', dict(S), 'differences', len(out))
    G = collections.defaultdict(list)
    for o in out:
        G[re.sub(r'^marker p[123]\.', 'marker p*.', o[1])].append(o)
    for k, os_ in sorted(G.items(), key=lambda q: -len(q[1])):
        bad = {o[0] for o in os_}
        print(f'\n* {k}: {len(os_)} in rows {sorted(bad)}\n    why:', '; '.join(why(rows, bad & every, every)) if bad & every else '')
        for o in os_[:(99 if v else 3)]:
            q = P.jdiff(o[3], o[4]) if isinstance(o[3], str) and isinstance(o[4], str) and '{' in o[3] else None
            x, y = (json.dumps(q[1], ensure_ascii=False), json.dumps(q[2], ensure_ascii=False)) if q else (o[3], o[4])
            print(f'    {o[1]} | {o[2][:70]} {o[5].split("actions/")[-1]}\n      G {str(x)[:330]}\n      L {str(y)[:330]}')
    # effective coverage: both values of a pair left a trace on GitHub
    if mode in (None, '', 'par'):
        ev = {'genv': 'genv', 'gpath': 'gpath', 'gsum': 'gsum', 'ann': 'ann', 'mask': 'mask', 'hash': 'hash', 'node': 'node', 'nwith': 'node', 'comp': 'comp', 'cwith': 'comp', 'dact': 'dact', 'dstep': 'dstep', 'bg': 'bg', 'upl': 'upl', 'dl': 'dl', 'cache': 'cache', 'fail': 'fail', 'co2': 'co2', 'ctx': 'ctx', 'svc': 'svc', 'setup': 'setup', 'fan': 'fan', 'gout': 'r', 'rshell': 'r', 'postif': 'post'}
        U = M.universe()
        got = set()
        for n in every:
            r = rows[n]
            L = [(f, r[f]) for f in M.NAMES if M.live(r, f) and (r[f] == 'none' or f not in ev or ev[f] in seen[n]) and 'p1' in seen[n]]
            got |= set(itertools.combinations(L, 2))
        print('\npairs that left a trace on GitHub:', len(got & U), 'of', len(U), '=', round(100 * len(got & U) / len(U), 1), '%')
