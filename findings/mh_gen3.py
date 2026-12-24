"""MH, third array: triples of the values of ten features (composite, call, matrix, container, job outputs, job if, continue-on-error, background,
GITHUB_ENV, checkout). The rows of the first two arrays count; new rows are added until <n> rows. All other features are random.
   python3 findings/mh_gen3.py <fixture prefix> <seed> <files per fixture> <n rows> <rows.json>..."""
import itertools, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mh_gen2 as G
T = ['comp', 'call', 'mx', 'cont', 'jout', 'jif', 'jcoe', 'bg', 'genv', 'coopt']


def trip(r):
    return set(itertools.combinations([(f, r[f]) for f in T], 3))


def ok(r):
    return not any((k, w) in G.BADSET.get((f, v), ()) for (f, v), (k, w) in itertools.combinations(r.items(), 2)) and not (r['wperm'] == 'empty' and r['jperm'] == 'contents' and r['call'] != 'none')


def fill(r, rnd):
    """random values for the other features"""
    for _ in range(200):
        q = dict(r)
        good = True
        for f in rnd.sample(G.NAMES, len(G.NAMES)):
            if f in q:
                continue
            o = [v for v in G.F[f] if not any((k, w) in G.BADSET.get((f, v), ()) for k, w in q.items())]
            if not o:
                good = False
                break
            q[f] = rnd.choice(o)
        if good and ok(q):
            return {f: q[f] for f in G.NAMES}


if __name__ == '__main__':
    pf, seed, per, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
    rnd = random.Random(seed)
    U = {c for fs in itertools.combinations(T, 3) for c in itertools.product(*[[(f, v) for v in G.F[f]] for f in fs])
         if not any(b in G.BADSET.get(a, ()) for a, b in itertools.combinations(c, 2))}
    old = [r for f in sys.argv[5:] for r in json.load(open(f))]
    left = U - set().union(*[trip(r) for r in old]) if old else set(U)
    print(len(U), 'triples,', len(U) - len(left), 'in the first arrays')
    rows = []
    while len(rows) < n and left:
        best, bn = None, -1
        S = sorted(left)
        for _ in range(60):
            c = dict(rnd.choice(S))
            for f in rnd.sample(T, len(T)):
                if f not in c:
                    o = [v for v in G.F[f] if not any((k, w) in G.BADSET.get((f, v), ()) for k, w in c.items())]
                    if not o:
                        break
                    c[f] = max(o, key=lambda v: (sum(tuple(sorted([(f, v), a, b], key=lambda z: T.index(z[0]))) in left for a, b in itertools.combinations(sorted(c.items(), key=lambda z: T.index(z[0])), 2)), rnd.random()))
            if len(c) == len(T) and ok({**dict.fromkeys(('wperm', 'jperm'), 'x'), **c}):
                m = len(trip(c) & left)
                if m > bn:
                    best, bn = c, m
        r = fill(best, rnd)
        if r:
            rows.append(r)
            left -= trip(r)
    print(len(rows), 'rows,', len(U) - len(left), 'of', len(U), 'triples =', round(100 * (1 - len(left) / len(U)), 1), '%')
    json.dump(rows, open(os.path.join(G.ROOT, 'findings', f'mh_rows_{pf}.json'), 'w'), indent=0)
    for i in range(0, len(rows), per):
        G.write(f'{pf}{i // per + 1}', [(j, rows[j]) for j in range(i, min(i + per, len(rows)))], seed)
