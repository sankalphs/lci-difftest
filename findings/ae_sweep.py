#!/usr/bin/env python3
"""AE sweep: the stored corpus with two lci builds side by side, in the default mode and with --hosted (Linux only).

ae_sweep.py run <d|h|t> <seconds> [n|fx...]  go on where $LC_WORK/res-<mode>/ stops. d: default mode, all fixtures; h: --hosted, a seeded
                                             sample spread over the prefixes; t: four runs in one clone (two with --no-cache, two plain),
                                             [n] fixtures of a second seeded sample, then the fixtures with known second-run effects.
ae_sweep.py again <d|h|t> <fx>...            three more runs of each build, one after the other
ae_sweep.py show <d|h|t> [fx...]             the fixtures where the builds differ in all repeats, with the GitHub side
ae_sweep.py worse <d|h|t>                    only what the older build has as GitHub and the new one has not (jobs paired without matrix values)
Both builds run on copies of one fresh clone with a fresh HOME, TMPDIR and tool cache of their own. When the first pair differs, two more
pairs run; a difference counts when no value of the new build is a value of the older one.
Env: LC_WORK (own folder, ends with /dt/ae, with gh/ and runs.json of LC), LCI (new), LCI_OLD (older), AE_OLDRES (modes/ of LK: names and times).
Uses the safety filter, the clone and the reader of lc_sweep.py and lk_sweep.py.
"""
import collections, concurrent.futures as cf, json, os, random, re, shutil, subprocess, sys, threading, time
sys.dont_write_bytecode = True
for _k in ('LC_WORK', 'LCI', 'LCI_OLD', 'AE_OLDRES'):
    if not os.environ.get(_k):
        sys.exit(_k + ' is empty')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lk_sweep as K  # noqa: E402
C, W, ROOT = K.C, K.W, K.ROOT
NEW, OLD = os.environ['LCI'], os.environ['LCI_OLD']
SEED = 1502
LEAVES = {'pt-min-ctrname'}  # leaves its container behind
_env, _l = K.env_of, K.lci1


def mine(p):
    q = os.path.realpath(p)
    if not W.endswith('/dt/ae') or not q.startswith((W + '/w/', W + '/tools-')):
        raise RuntimeError('not mine: ' + q)
    return q


def wipe(p):
    q = mine(p)
    if os.path.lexists(p):
        subprocess.run(['chmod', '-R', 'u+rwX', q], capture_output=True)
        shutil.rmtree(q, ignore_errors=True)


def env_of(rd, build):
    e = _env(rd)
    e.update(CARGO_HOME=rd + '/cargo', XDG_CACHE_HOME=rd + '/home/.cache', LCI_TOOL_CACHE=W + '/tools-' + build, LANG='C.UTF-8')
    for d in (e['CARGO_HOME'], e['LCI_TOOL_CACHE']):
        os.makedirs(d, exist_ok=True)
    for k in [x for x in e if x in ('AE_OLDRES', 'CLAUDECODE', 'AI_AGENT', 'S') or x.startswith(('AWS_', 'CLAUDE'))]:
        e.pop(k)
    return e


K.wipe = wipe


def lci(fx, w, rd, env, args, exe):
    with K.slot():
        t = json.dumps(_l(fx, w, rd, env, args, exe))
    for x, y in ((r'RUN/tmp/lci-u\d+/lci-(slots/[0-9a-f]+/w|ws-\w+)/' + re.escape(fx), 'WS'), (r'RUN/tmp/lci-u\d+/lci-temp-\d+', 'TEMP'), (r'RUN/tmp/lci-temp-\d+', 'TEMP'), (r'RUN/tmp/lci-u\d+/lci-\w+', 'TMPD')):
        t = re.sub(x, y, t)
    return json.loads(t)


def plain(fx, w, rd, env, exe):
    """A run with the leg cache: K.lci1 puts --no-cache first, so an own wrapper drops it."""
    sh = rd + '/plain.sh'
    with open(sh, 'w') as f:
        f.write('#!/bin/bash\na=("$@"); b=(); for x in "${a[@]}"; do [ "$x" = --no-cache ] || b+=("$x"); done\nexec "%s" "${b[@]}"\n' % exe)
    os.chmod(sh, 0o755)
    return lci(fx, w, rd, env, [], sh)


def pair(fx, src, top, i, mode, o):
    for b, exe in (('n', NEW), ('o', OLD)) if i % 2 == 0 else (('o', OLD), ('n', NEW)):
        rd = '%s/%s%d' % (top, b, i)
        w = rd + '/' + fx
        os.makedirs(rd)
        subprocess.run(['cp', '-a', src, w], check=True)
        env = env_of(rd, b)
        subprocess.run(['git', '-C', w, 'update-index', '-q', '--refresh'], env=env, capture_output=True)
        s0, rr = K.snap(w, env), []
        for k in range(4 if mode == 't' else 1):
            t0 = K.tc() if mode == 'h' else 0
            r = lci(fx, w, rd, env, ['--hosted'] if mode == 'h' else [], exe) if k < 2 else plain(fx, w, rd, env, exe)
            if mode == 'h' and K.tc() != t0:
                r['toolcache'] = sorted(set(K.tc()) ^ set(t0))
            s1 = K.snap(w, env)
            r['repo'] = K.changed(s0, s1)
            s0 = s1
            rr.append(r)
        o[b].append(rr)
        wipe(rd)


def same(t):
    """The same names for the folders of both builds (0816af9d has RUNNER_TEMP one level deeper, #1055) and for the runs."""
    t = re.sub(r'TMPD/lci-temp-\d+', 'TEMP', t)
    t = re.sub(r'TMPD/lci-(slots/[0-9a-f]+/w|ws-\w+)', 'WS', t)
    return re.sub(r'\d{8}T\d{6}Z-\w+', 'RUNID', re.sub(r'/tools-[no]\b', '/tools', t))


def num(t):
    return re.sub(r'\b[0-9a-f]{7,}\b|\d+', 'N', same(t))


def flat(rr):
    """{key: value} of one or more runs in a clone."""
    o = {}
    for k, r in enumerate(rr):
        p = 'run%d|' % (k + 1) if len(rr) > 1 else ''
        o[p + 'exit'], o[p + 'err'] = str(r['exit']), num(r['err'] or '')
        for n in ('gaps', 'warnings'):
            for x in r.get(n) or []:
                o[p + n + '|' + num(x)] = 'yes'
        for x in r.get('notes') or []:
            o[p + 'note|' + num(x)] = 'yes'
        for f, m in r.get('invalid') or []:
            o[p + 'invalid|' + f] = m
        for a, v in (r.get('repo') or {}).items():
            o[p + 'repo|' + a] = re.sub(r'\b[0-9a-f]{40}\b', 'SHA', json.dumps(v))
        c = collections.Counter()
        for j in r['jobs']:
            n = j['wf'] + '/' + j['name']
            c[n] += 1
            q = p + 'job|' + n + ('#%d' % c[n] if c[n] > 1 else '') + '|'
            o[q + 'result'], o[q + 'reason'] = j['c'], num(j['r'])
            o[q + 'steps'] = json.dumps([[num(s[0] or ''), s[1], num(s[2])] for s in j['steps']])
            o[q + 'codes'] = str(j['ec'])
            for m, v in j['mk'].items():
                o[q + 'DIFF::' + m] = same(v)
            o[q + 'ann'] = json.dumps(sorted([a[0], num(str(a[1])), num(str(a[2])), a[3], a[4]] for a in j['ann']))
    return o


def delta(o):
    """What differs in all repeats: {key: [old values, new values]}."""
    n, d = [flat(x) for x in o['n']], [flat(x) for x in o['o']]
    r = {}
    for k in sorted(set().union(*n, *d)):
        a, b = {x.get(k) for x in d}, {x.get(k) for x in n}
        if not a & b and not (len(a) > 1 and len(b) > 1):  # a value that is new in each run says nothing
            r[k] = [sorted(map(str, a)), sorted(map(str, b))]
    return r


def fixture(fx, v, mode, slot, more=0):
    top, o = W + '/w/%d' % slot, {'fx': fx, 'n': [], 'o': []}
    K.leftovers(top)
    wipe(top)
    try:
        gh = C.github(fx, v.get('runs') or [])
        if sum(len(x['jobs']) for x in gh) > 130:
            raise RuntimeError('too many jobs for the time limit')
        os.makedirs(top)
        src = top + '/c/' + fx
        K.clone(fx, src, v.get('sha'), env_of(top + '/c', 'n'))
        if mode == 'h' and K.hosted_ok(src):
            raise RuntimeError('no --hosted: ' + K.hosted_ok(src))
        pair(fx, src, top, 0, mode, o)
        o['first'] = len(delta(o))
        for i in range(1, 1 + max(more, 2 if o['first'] else 0)):
            pair(fx, src, top, i, mode, o)
    except Exception as e:
        o['skip'] = (repr(e) + ' ' + str((getattr(e, 'stderr', b'') or b'')[-200:]))[:400]
    K.leftovers(top)
    wipe(top)
    return o


def spread(names, seed):
    """Seeded order that takes one fixture of each prefix in turn."""
    g, rnd = collections.defaultdict(list), random.Random(seed)
    for n in sorted(names):
        g[n.split('-')[0]].append(n)
    ps = sorted(g)
    rnd.shuffle(ps)
    for p in ps:
        rnd.shuffle(g[p])
    out = []
    while any(g.values()):
        out += [g[p].pop() for p in ps if g[p]]
    return out


def order(mode, n):
    t, h = {}, {}
    for f in os.listdir(os.environ['AE_OLDRES']):
        if f.endswith('.json'):
            o = json.load(open(os.environ['AE_OLDRES'] + '/' + f))
            t[f[:-5]] = o['r']['s1']['s']
            if 'hosted' in o['r']:
                h[f[:-5]] = o['r']['hosted']['s']
    rest = ['a-go-test', 'md-min-needsall', 'mo-go1', 'np-pylist', 'nx-gen1', 'nx-gen2', 'nx-min-callmxout', 'nx-min-legbarrier', 'rt-co2-iso', 'yk-steps']  # not reached by LK
    if mode == 'd':
        c = spread([x for x in t if t[x] <= 6], SEED) + sorted([x for x in t if t[x] > 6], key=lambda x: (t[x], x))
        return [x for x in c if t[x] <= 20] + rest + [x for x in c if t[x] > 20]
    if mode == 'h':
        return spread([x for x in h if h[x] <= 10], SEED + 1)
    a = spread([x for x in t if t[x] <= 10], SEED + 2)[:n]
    b = {x for v in json.load(open(ROOT + '/findings/lk_classes.json'))['classes']['B'].values() for x in v}
    return a + sorted(x for x in b if x in t and x not in a)


def run(mode, secs, names):
    ix, md = json.load(open(ROOT + '/findings/lc_index.json')), W + '/res-' + mode
    os.makedirs(md, exist_ok=True)
    done = {f[:-5] for f in os.listdir(md)}
    n = int(names[0]) if names and names[0].isdigit() else 150
    todo = names if names and not names[0].isdigit() else [x for x in order(mode, n) if x not in done and x in ix and x not in LEAVES]
    end, it, cv, st = time.time() + secs, iter(list(enumerate(todo))), threading.Condition(), {'run': 0, 'clean': False}

    def worker(slot):
        while time.time() < end:
            with cv:
                cv.wait_for(lambda: not st['clean'])
                i, fx = next(it, (None, None))
                if fx is None:
                    return
                st['run'] += 1
            try:
                o = fixture(fx, ix[fx], mode, slot)
            except Exception as e:
                o = {'fx': fx, 'n': [], 'o': [], 'skip': 'driver: ' + repr(e)[:300]}
            d = {} if o.get('skip') else delta(o)
            json.dump(o, open(md + '/' + fx + '.tmp', 'w')); os.rename(md + '/' + fx + '.tmp', md + '/' + fx + '.json')
            print(time.strftime('%H:%M:%S'), '%d/%d' % (i + 1, len(todo)), fx, [[r['s'] for r in x] for x in o['n'][:1] + o['o'][:1]], o.get('skip') or ('DIFF %d' % len(d) if d else 'unstable' if o['first'] else ''), flush=True)
            tc = [r['toolcache'] for x in o['n'] + o['o'] for r in x if r.get('toolcache')]
            if tc:
                print('TOOLCACHE changed', tc, flush=True)
            with cv:
                st['run'] -= 1; cv.notify_all()
                if not st['clean'] and i % 5 == 0 and sum(K.du(W + '/tools-' + b) for b in 'no' if os.path.isdir(W + '/tools-' + b)) > 700:
                    st['clean'] = True
                    cv.wait_for(lambda: st['run'] == 0)
                    for b in 'no':
                        wipe(W + '/tools-' + b)
                    st['clean'] = False; cv.notify_all()
            if i % 10 == 0 and K.du(W) > 1700:
                print('DISK', K.du(W), flush=True); os._exit(3)
    k = int(os.environ.get('LK_JOBS', '4'))  # clones and copies at a time; K.slot allows two lci
    with cf.ThreadPoolExecutor(k) as ex:
        [f.result() for f in [ex.submit(worker, s + {'d': 0, 'h': 10, 't': 20}[mode]) for s in range(k)]]


def show(mode, names):
    c, md = collections.Counter(), W + '/res-' + mode
    for f in sorted(os.listdir(md)):
        if not f.endswith('.json') or names and f[:-5] not in names:
            continue
        o = json.load(open(md + '/' + f)); c['all'] += 1
        if o.get('skip'):
            c['skip'] += 1; print('--', o['fx'], o['skip'][:160]); continue
        d = delta(o)
        c['diff' if d else 'unstable' if o['first'] else 'same'] += 1
        if not d:
            continue
        gh = C.github(o['fx'], [])
        a, b = ([K.rows(o['fx'], gh, x[k]) for x in o[s][:1] for k in range(len(x))] for s in 'on')
        print('##', o['fx'], len(o['n']), 'repeats; rows against GitHub: old', [len(x) for x in a], 'new', [len(x) for x in b])
        for k, (x, y) in d.items():
            print('   ', k[:200], '\n        old:', ' // '.join(x)[:300], '\n        new:', ' // '.join(y)[:300])
        for i, (x, y) in enumerate(zip(a, b)):
            for k in sorted(set(y) - set(x)):
                print('    WORSE?', i + 1, k[:150], '=>', y[k][:400])
            for k in sorted(set(x) - set(y)):
                print('    better', i + 1, k[:150], '=>', x[k][:200])
    print(dict(c))


def items(jobs):
    """{job without matrix values | item: Counter of values} of one side."""
    o = collections.defaultdict(collections.Counter)
    for wf, j in jobs:
        b = wf + '/' + re.sub(r' ?\([^()]*\)', '', j['name'])
        o[b + '|result'][j['c']] += 1
        for m, v in j['mk'].items():
            o[b + '|DIFF::' + m][same(v)] += 1
        for c in j['ec']:
            o[b + '|code'][c] += 1
        for t in j['steps']:
            if not re.match(r'Set up job|Complete job|Post |Pre |Initialize|Stop cont|Wait for all', t[0] or ''):
                o[b + '|step ' + (t[0] or '')[:60]][t[1]] += 1
        for a in j['ann']:
            o[b + '|ann ' + a[0] + ' ' + num(str(a[1]))[:200]][str(a[3:5])] += 1
    return o


def worse(mode):
    md = W + '/res-' + mode
    for f in sorted(os.listdir(md)):
        o = json.load(open(md + '/' + f)) if f.endswith('.json') else {'skip': 1}
        if o.get('skip') or not o['first']:
            continue
        g = items([(r['wf'], j) for r in C.github(f[:-5], []) for j in r['jobs']])
        for i in range(len(o['n'][0])):
            n, d = ([items([(j['wf'], j) for j in rr[i]['jobs']]) for rr in o[q]] for q in 'no')
            for k in sorted(set(g).union(*n, *d)):
                if all(x.get(k) == g.get(k) for x in d) and not any(x.get(k) == g.get(k) for x in n):
                    print(f[:-5], i + 1, k[:150], '| GitHub and old:', dict(g.get(k) or {}), '| new:', dict(n[0].get(k) or {}))


if __name__ == '__main__':
    os.makedirs(W + '/w', exist_ok=True)
    c = sys.argv[1]
    if c == 'run':
        run(sys.argv[2], int(sys.argv[3]), sys.argv[4:])
    elif c == 'again':
        ix, md = json.load(open(ROOT + '/findings/lc_index.json')), W + '/res-' + sys.argv[2]
        for fx in sys.argv[3:]:
            o = fixture(fx, ix[fx], sys.argv[2], 30, 2)
            json.dump(o, open(md + '/' + fx + '.json', 'w'))
            print(fx, o.get('skip') or len(delta(o)), flush=True)
    elif c == 'show':
        show(sys.argv[2], sys.argv[3:])
    elif c == 'worse':
        worse(sys.argv[2])
