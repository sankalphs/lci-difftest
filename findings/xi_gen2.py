"""XI round 2: seeded random matrices + strategy / fail-fast / key-case / Windows checks.

  python findings/xi_gen2.py <fixture> [seed]     write fixtures/<fixture> (default xi-fuzz2)

Random cases: 1-3 keys (a, b, c in random YAML order), exactly typed values that no loose
rule (#78) makes equal, 0-2 excludes (partial or full, some match nothing), 0-3 includes
built from existing combos (same values + new key, one changed value, only new keys, a key
an earlier include added, a subset of original keys), at most 12 product legs.
Each leg prints the xi_gen marker and DIFF::<case>_s.<job-index>=<toJSON(strategy)>.
"""
import json, os, random, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xi_gen  # noqa: E402

ROOT = xi_gen.ROOT
STEP = xi_gen.STEP + r'''      - shell: bash
        env:
          S: ${{ toJSON(strategy) }}
        run: |
          printf 'DIFF::%s=%s\n' "${{ github.job }}_s.${{ strategy.job-index }}" "$(printf '%s' "$S" | sed 's/^ *//' | tr -d '\r\n')"
'''

# no two values are loosely equal on GitHub (case, number text, '' = null, 'true' = true)
POOL = ['x', 'y', 'zz', 'Qa', 'w-1', 1, 2, 3.5, -4, 0, True, False]
OBJ = [{'k': 1}, {'k': 2}, {'k': 1, 'j': 'v'}, [1], [1, 2]]
NEWK = ['e', 'f', 'g']


def flow(v):
    return json.dumps(v, ensure_ascii=False)


def mflow(pairs):
    """flow mapping text from (key, value) pairs, in order."""
    return '{' + ', '.join(f'{k}: {flow(v)}' for k, v in pairs) + '}'


def gen_case(rnd):
    while True:
        keys = rnd.sample(['a', 'b', 'c'], rnd.randint(1, 3))
        objs = rnd.random() < 0.12
        axes = []
        size = 1
        for k in keys:
            n = rnd.randint(1, 3)
            vals = rnd.sample(POOL + (OBJ if objs else []), n)
            axes.append((k, vals))
            size *= n
        if size <= 12:
            break
    combos = [{}]
    for k, vals in axes:
        combos = [dict(c, **{k: v}) for c in combos for v in vals]
    excs = []
    for _ in range(rnd.choice([0, 0, 1, 1, 2])):
        c = rnd.choice(combos)
        sub = rnd.sample(list(c), rnd.randint(1, len(c)))
        e = [(k, c[k]) for k in sub]
        if rnd.random() < 0.2:  # matches nothing
            k = rnd.choice(sub)
            e = [(kk, ('none' if kk == k else v)) for kk, v in e]
        excs.append(e)
    incs = []
    added = {}
    for _ in range(rnd.choice([0, 1, 1, 2, 2, 3])):
        c = rnd.choice(combos)
        kind = rnd.choice(['full', 'changed', 'newonly', 'added', 'subset', 'newcombo'])
        nk = rnd.choice(NEWK)
        nv = rnd.choice(POOL)
        e = []
        if kind == 'full':
            e = list(c.items()) + [(nk, nv)]
        elif kind == 'changed':
            k = rnd.choice(list(c))
            e = [(kk, ('chg' if kk == k else v)) for kk, v in c.items()] + [(nk, nv)]
        elif kind == 'newonly':
            e = [(nk, nv)]
        elif kind == 'added' and added:
            ak = rnd.choice(list(added))
            e = [(ak, added[ak] if rnd.random() < 0.6 else rnd.choice(POOL)), (nk, nv)]
        elif kind == 'subset':
            sub = rnd.sample(list(c), rnd.randint(1, len(c)))
            e = [(k, c[k]) for k in sub] + [(nk, nv)]
        else:
            e = [(keys[0], 'new' + str(rnd.randint(0, 9))), (nk, nv)]
        if not e:
            e = [(nk, nv)]
        if rnd.random() < 0.4:
            rnd.shuffle(e)
        for k, v in e:
            if k in NEWK:
                added[k] = v
        incs.append(dict(e) and list(dict(e).items()))
    pairs = list(axes)
    if incs:
        pairs.append(('include', '__INC__'))
    if excs:
        pairs.append(('exclude', '__EXC__'))
    parts = []
    for k, v in pairs:
        if k == 'include':
            parts.append('include: [' + ', '.join(mflow(e) for e in incs) + ']')
        elif k == 'exclude':
            parts.append('exclude: [' + ', '.join(mflow(e) for e in excs) + ']')
        else:
            parts.append(f'{k}: {flow(v)}')
    return '{' + ', '.join(parts) + '}'


def job(cid, m, extra='', strat='', runs_on='ubuntu-latest', step=STEP, ff='false'):
    ffl = f'      fail-fast: {ff}\n' if ff is not None else ''
    return (f'  {cid}:\n{extra}    strategy:\n{ffl}{strat}      matrix: {m}\n'
            f'    runs-on: {runs_on}\n{step}')


FAILSTEP = STEP + r'''      - shell: bash
        run: |
          if [ "${{ matrix.a }}" = "${{ matrix.fail }}" ]; then echo "DIFF::${{ github.job }}_f.${{ strategy.job-index }}=fail"; exit 1; fi
          echo "DIFF::${{ github.job }}_f.${{ strategy.job-index }}=ok"
'''

CASESTEP = STEP + r'''      - shell: bash
        run: |
          echo "DIFF::${{ github.job }}_r.${{ strategy.job-index }}=[${{ matrix.A }}][${{ matrix.Node-Version }}][${{ matrix['A'] }}][${{ toJSON(matrix.*) }}]" | tr -d '\r\n'; echo
'''


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'xi-fuzz2'
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 20261207
    rnd = random.Random(seed)
    d = os.path.join(ROOT, 'fixtures', name)
    shutil.rmtree(d, ignore_errors=True)
    wd = os.path.join(d, '.github', 'workflows')
    os.makedirs(wd)
    cases = [gen_case(rnd) for _ in range(150)]
    per = 25
    for f in range(0, len(cases), per):
        body = ''.join(job(f'q{i:03d}', m) for i, m in enumerate(cases[f:f + per], start=f))
        open(os.path.join(wd, f'q{f // per:02d}.yml'), 'w', newline='\n', encoding='utf-8').write(
            f'name: q{f // per:02d}\non: push\njobs:\n{body}')
    # extras: fail-fast / max-parallel (deterministic with max-parallel 1), key case on read
    ex = ''
    ex += job('f01', '{a: [1, 2, 3, 4], include: [{fail: 2}]}', strat='      max-parallel: 1\n', step=FAILSTEP, ff=None)
    ex += job('f02', '{a: [1, 2, 3], include: [{fail: 1}]}', strat='      max-parallel: 1\n', step=FAILSTEP, ff='true')
    ex += job('f03', '{a: [1, 2, 3], include: [{fail: 2}]}', strat='      max-parallel: 1\n', step=FAILSTEP, ff='false')
    ex += job('f04', '{a: [1, 2, 3], include: [{fail: 3}, {a: 9, fail: 3}]}', strat='      max-parallel: 1\n',
              step=FAILSTEP, ff=None)
    ex += job('k01', '{a: [x, y], node-version: [18], include: [{A: x, Extra: 1}]}', step=CASESTEP)
    ex += job('k02', '{a: [x], include: [{b: 1}, {B: 2}]}', step=CASESTEP)
    ex += job('k03', xi_gen.fj('{"a":["x"],"Node-version":[1],"include":[{"A":"x","e":1}]}'), step=CASESTEP)
    ex += job('t01', '{a: [x, y], b: [1, 2]}', strat='      max-parallel: 3\n', ff='true')
    ex += job('t02', '{a: [x]}', strat='      max-parallel: 300\n', ff=None)
    ex += job('t03', '{a: [x]}', strat="      max-parallel: ${{ fromJSON('2') }}\n",
              ff="${{ github.event_name == 'push' }}")
    open(os.path.join(wd, 'x00.yml'), 'w', newline='\n', encoding='utf-8').write(
        f'name: x00\non: push\njobs:\n{ex}')
    # Windows legs: os axis + include per os
    w = ''
    w += job('w01', '{os: [ubuntu-latest, windows-latest], v: [1, 2], include: [{os: windows-latest, sh: pwsh}, '
             '{os: ubuntu-24.04, v: 1}], exclude: [{os: ubuntu-latest, v: 2}]}', runs_on='${{ matrix.os }}')
    w += job('w02', '{os: [windows-latest], include: [{os: windows-latest, path: "C:\\\\x y\\\\z"}, '
             '{os: windows-2025, v: 1}]}', runs_on='${{ matrix.os }}')
    open(os.path.join(wd, 'w00.yml'), 'w', newline='\n', encoding='utf-8').write(
        f'name: w00\non: push\njobs:\n{w}')
    open(os.path.join(d, 'README.md'), 'w').write(f'XI matrix fuzz round 2, findings/xi_gen2.py seed {seed}\n')
    print(name, len(cases), 'random cases + extras')


if __name__ == '__main__':
    main()
