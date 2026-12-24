"""MN: put the base and its variants side by side in one fixture, so that one GitHub push checks the relations.
   MNS=<work dir> python3 findings/mn_rel.py gen <new fixture> <base fixture> [t1,t2,...]
   MNS=<work dir> python3 findings/mn_rel.py cmp <fixture>          after harness/linux_host.py all <fixture>: GitHub variant against GitHub base, and lci against GitHub"""
import json, os, re, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mn_meta as M


def gen(new, base, ts):
    out = f'{M.ROOT}/fixtures/{new}'
    if os.path.exists(out):
        shutil.rmtree(out)
    shutil.copytree(f'{M.ROOT}/fixtures/{base}', out)
    shutil.rmtree(out + '/.github')
    os.makedirs(out + '/.github/workflows')
    for t in ts:
        w = f'{M.S}/t/rel-{new}-{t}'
        if os.path.exists(w):
            shutil.rmtree(w)
        shutil.copytree(f'{M.ROOT}/fixtures/{base}', w)
        c = M.Ctx(w)
        if t != 'base':
            getattr(M, 'T_' + t)(c)
            c.save()
        s = t.replace('_', '')

        def fix(x):
            return x.replace('./.github/actions/', f'./.github/a-{s}/').replace('./.github/workflows/', f'./.github/workflows/{s}--')
        if os.path.isdir(w + '/.github/actions'):
            shutil.copytree(w + '/.github/actions', f'{out}/.github/a-{s}')
        for r, _, fs in os.walk(f'{out}/.github/a-{s}'):
            for f in fs:
                p = os.path.join(r, f)
                x = open(p, encoding='utf-8').read()
                open(p, 'w', encoding='utf-8').write(fix(x))
        for f in os.listdir(w + '/.github/workflows'):
            x = open(f'{w}/.github/workflows/{f}', encoding='utf-8', newline='').read()
            open(f'{out}/.github/workflows/{s}--{f}', 'w', encoding='utf-8', newline='').write(fix(x))
        for f in os.listdir(w):      # script files
            if f == 'zqs':
                shutil.copytree(f'{w}/{f}', f'{out}/zqs', dirs_exist_ok=True)
        assert os.path.realpath(w).startswith(os.path.realpath(M.S) + '/t/')
        shutil.rmtree(w)
    print(new, len(os.listdir(out + '/.github/workflows')), 'files')


def side(fx, gh):
    """{variant: {job name: row}} with the names mapped"""
    d = f'{M.ROOT}/out/{fx}'
    js = json.load(open(d + ('/gh.json' if gh else '/linux.json')))['jobs']
    import collections
    o = collections.defaultdict(dict)
    N = lambda n: M.clean(re.sub(r'\$\{\{.*?\}\}', '<e>', re.sub(r'\./\.github/a-\w+/', './.github/actions/', n or '')).rstrip('/'))
    for k, v in js.items():
        f, _, n = k.partition('/')
        t, _, b = f.partition('--')
        n = N(re.sub(r'(^|/)zqcaller / ', r'\1', n))
        if v['conclusion'] == 'skipped' and '<e>' in n:
            n = 'SKIP'
        text = None
        if gh:
            p = f"{d}/gh-{v['url'].split('/')[-1]}.log"
            text = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        m, a = collections.defaultdict(list), []
        if gh:
            import difftest as D
            for ln in text.splitlines():
                ln = D.TS.sub('', ln)
                if ln.startswith('DIFF::'):
                    i, _, z = ln[6:].partition('=')
                    m[M.clean(i)].append(M.clean(z))
                x = re.match(r'##\[(error|warning|notice)\](.*)', ln)
                if x:
                    a.append((x[1], M.clean(x[2])))
        else:
            m = {M.clean(i): [M.clean(z)] for i, z in v['markers'].items()}
        st = [(N(s[0]), s[1]) for s in v['steps'] if not re.match(r'(Set up job|Complete job|Post |Set up runner|zqnoop|Initialize cont|Stop cont)', s[0] or '') and not (s[0] or '').endswith('(post)')]
        o[t][b + '/' + n] = {'c': v['conclusion'], 'steps': st, 'm': dict(m), 'ann': sorted(a)}
    return o


def diff(a, b, what, ann=True):
    n = 0
    for k in sorted(set(a) | set(b)):
        x, y = a.get(k), b.get(k)
        if re.search(r'/(njA|njB|njC|dup-|gen$)', k) or k.endswith('/caller'):
            continue
        if x is None or y is None:
            print('  ', what, k, 'only', 'second' if x is None else 'first', (x or y)['c'])
            n += 1
            continue
        for f in ('c', 'steps', 'ann'):
            if x[f] != y[f] and (f != 'ann' or ann):
                p, q = x[f], y[f]
                if f != 'c':
                    p, q = [z for z in p if z not in q], [z for z in q if z not in p]
                print('  ', what, k, f, M.short(p, 300), '->', M.short(q, 300))
                n += 1
        for i in sorted(set(x['m']) | set(y['m'])):
            if (x['m'].get(i) or [None])[-1] != (y['m'].get(i) or [None])[-1]:
                print('  ', what, k, 'm.' + i, M.short(x['m'].get(i), 400), '->', M.short(y['m'].get(i), 400))
                n += 1
    return n


def main():
    if sys.argv[1] == 'gen':
        ts = sys.argv[4].split(',') if len(sys.argv) > 4 else [k[2:] for k in vars(M) if k.startswith('T_')]
        gen(sys.argv[2], sys.argv[3], ['base'] + ts)
        return
    G, H = side(sys.argv[2], True), side(sys.argv[2], False)
    for t in sorted(set(G) | set(H)):
        print('--', t, 'GitHub jobs', len(G.get(t, {})))
        if t != 'base':
            diff(G['base'], G.get(t, {}), 'REL ')
        diff(G.get(t, {}), H.get(t, {}), 'LCI ', ann=False)


if __name__ == '__main__':
    main()
