#!/usr/bin/env python3
"""Covering arrays (pairs) over the inputs of the actions that lci replaces with its own code.

Usage: python3 findings/mo_gen.py <set>...   writes fixtures/mo-<set>; deterministic (seed = name of the set).
Every pair of two valid values occurs in a row without an invalid value; an invalid value occurs with every value of
each other factor in rows that have no other invalid value (an error of one input would hide the other one).
A row is one action call and one probe step that prints DIFF::<case>.<what>=<value>.
"""
import itertools, json, os, random, sys, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Bad(str):
    """A value that the action refuses (or that we expect it to refuse)."""


class Key:
    """An input written with another key (letter case)."""
    def __init__(self, key, val):
        self.key, self.val = key, val

    def __repr__(self):
        return f'{self.key}: {self.val!r}'


ABS = None  # input not given


def isbad(v):
    return isinstance(v, Bad) or (isinstance(v, Key) and isinstance(v.val, Bad))


def cover(factors, seed, tries=60, skip=lambda r: False):
    """Rows (dicts) so that each pair of values occurs once. Returns rows and the number of pairs."""
    rnd = random.Random(seed)
    names = list(factors)
    vals = {n: list(factors[n]) for n in names}
    todo = set()
    for a, b in itertools.combinations(range(len(names)), 2):
        for i, x in enumerate(vals[names[a]]):
            for j, y in enumerate(vals[names[b]]):
                if isbad(x) and isbad(y):
                    continue
                if skip({names[a]: x, names[b]: y}):
                    continue
                todo.add((a, i, b, j))
    total, rows = len(todo), []
    good = {n: [i for i, v in enumerate(vals[n]) if not isbad(v)] for n in names}

    def gain(row):
        g = 0
        its = sorted(row.items())
        for k, (a, i) in enumerate(its):
            for b, j in its[k + 1:]:
                g += (a, i, b, j) in todo
        return g

    while todo:
        best = None
        a, i, b, j = rnd.choice(sorted(todo)[:40])
        for _ in range(tries):
            row = {a: i, b: j}
            bad = isbad(vals[names[a]][i]) or isbad(vals[names[b]][j])
            order = [k for k in range(len(names)) if k not in row]
            rnd.shuffle(order)
            for k in order:
                cands = []
                for v in (good[names[k]]):
                    d = {names[x]: vals[names[x]][y] for x, y in row.items()}
                    d[names[k]] = vals[names[k]][v]
                    if skip(d):
                        continue
                    g = sum(((min(k, x), v if k < x else y, max(k, x), y if k < x else v) in todo) for x, y in row.items())
                    cands.append((g, rnd.random(), v))
                row[k] = max(cands)[2]
            g = gain(row)
            if best is None or g > best[0]:
                best = (g, row)
        row = best[1]
        its = sorted(row.items())
        for k, (a, i) in enumerate(its):
            for b, j in its[k + 1:]:
                todo.discard((a, i, b, j))
        rows.append({names[k]: vals[names[k]][v] for k, v in sorted(row.items())})
    return rows, total


def q(s):
    if isinstance(s, bool):
        return 'true' if s else 'false'
    if isinstance(s, (int, float)):
        return str(s)
    return json.dumps(str(s), ensure_ascii=False)


def withs(row, factors, drop=()):
    out = []
    for n in factors:
        if n in drop:
            continue
        v = row[n]
        if v is ABS:
            continue
        k = n
        if isinstance(v, Key):
            k, v = v.key, v.val
        out.append((k, v))
    return out


def step(id_, uses, kv, extra=''):
    s = f'      - id: {id_}\n        name: {id_}\n        continue-on-error: true\n        uses: {uses}\n{extra}'
    if kv:
        s += '        with:\n' + ''.join(f'          {k}: {q(v)}\n' for k, v in kv)
    return s


def run(name, script, env=None, extra=''):
    s = f'      - name: {name}\n        if: always()\n{extra}'
    if env:
        s += '        env:\n' + ''.join(f'          {k}: {v}\n' for k, v in env.items())
    return s + '        run: |\n' + ''.join('          ' + l + '\n' if l else '\n' for l in script.strip('\n').split('\n'))


def probe(id_, what, extra_env=None):
    env = {'O': '${{ toJSON(steps.%s.outputs) }}' % id_, 'C': '${{ steps.%s.outcome }}' % id_}
    env.update(extra_env or {})
    return run('p ' + id_, f'bash "$RUNNER_TEMP/p.sh" {id_} {what}', env)


def job(name, steps, needs=None, extra=''):
    return (f'  {name}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6\n' + (f'    needs: {needs}\n' if needs else '') + extra
            + '    steps:\n' + ''.join(steps))


def boot(script):
    return run('boot', "cat > \"$RUNNER_TEMP/p.sh\" <<'XEOF'\n" + script.strip('\n') + "\nXEOF")


def write(name, files, cfg=None):
    d = os.path.join(ROOT, 'fixtures', name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    for p, t in files.items():
        f = os.path.join(d, p)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w', encoding='utf-8').write(t)
    if cfg:
        json.dump(cfg, open(os.path.join(d, 'difftest.json'), 'w'), indent=1)


def plan(name, rows):
    """findings/mo_rows/<set>.json: the row of each case, for the comparison."""
    d = os.path.join(ROOT, 'findings', 'mo_rows')
    os.makedirs(d, exist_ok=True)
    json.dump(rows, open(os.path.join(d, name + '.json'), 'w'), indent=0, default=repr)


def chunks(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


# ---------------------------------------------------------------- checkout
CO_PROBE = r'''
id=$1; d=${2:-.}
say() { echo "DIFF::$id.$1=$2"; }
nz() { sed -e "s#${GITHUB_WORKSPACE}#WS#g" -e "s#${RUNNER_TEMP}#T#g" -e "s#$HOME#H#g" -e 's#[0-9a-f]\{8\}-[0-9a-f-]\{27\}#UUID#g'; }
say outcome "$C"
say out "$(jq -cS . <<<"$O" | nz)"
cd "$GITHUB_WORKSPACE"
say top "$(ls -A | sort | tr '\n' ' ')"
cd "$d" 2>/dev/null || { say nodir 1; exit 0; }
[ -e .git ] || { say nogit 1; exit 0; }
say head "$(git symbolic-ref -q HEAD || echo detached)"
say sha "$([ "$(git rev-parse HEAD 2>/dev/null)" = "$GITHUB_SHA" ] && echo tested || echo other)"
say shallow "$(git rev-parse --is-shallow-repository)"
say remote "$(git remote -v | nz | tr '\n\t' '; ')"
say files "$(git ls-files -t 2>/dev/null | sort | tr '\n' ' ')"
say disk "$(find . -path ./.git -prune -o -type f -print | sort | tr '\n' ' ')"
say status "$(git status --porcelain=v2 --branch --ignored | grep -v branch.oid | nz | tr '\n' ';')"
say refs "$(git for-each-ref --format='%(refname)' | grep -E "fx/$FX\$|refs/heads|HEAD|detached" | sort | tr '\n' ' ')"
n=$(git for-each-ref refs/remotes | wc -l); say nref "$([ $n -gt 1 ] && echo many || echo $n)"
n=$(git tag | wc -l); say ntag "$([ $n -gt 1 ] && echo many || echo $n)"
say config "$(git config --local --list | grep -viE '^core\.|^extensions\.' | sed -E 's/(extraheader=).*/\1X/I' | nz | sort | tr '\n' ';')"
say core "$(git config --local --list | grep -iE '^core\.|^extensions\.' | nz | sort | tr '\n' ';')"
say sparse "$(cat .git/info/sparse-checkout 2>/dev/null | tr '\n' ',')"
say glob "$(git config --global --list 2>/dev/null | grep -v '^user\.' | nz | sort | tr '\n' ';')"
say mode "$(stat -c %a . src/run.sh 2>/dev/null | tr '\n' ' ')"
'''
CO_FILES = {'README.md': 'mo\n', 'src/a.txt': 'a\n', 'src/b.txt': 'b\n', 'src/run.sh': '#!/bin/sh\necho hi\n', 'docs/x.md': 'x\n',
            'docs/deep/y.md': 'y\n', 'sub/keep.txt': 'k\n', '.gitignore': '*.log\nbuild/\n', 'data/big.txt': 'data\n' * 50}


def co_factors(fx):
    return {
        'ver': ['v3', 'v4', 'v4.1.7', 'v5', 'v6', 'v7'],
        'pre': ['keep', 'wipe', 'dirty', 'lock'],
        'repository': [ABS, '', '${{ github.repository }}', 'SankalphS/LCI-difftest', Bad('nonsense'), Bad('a/b/c')],
        'ref': [ABS, '', 'fx/' + fx, 'refs/heads/fx/' + fx, '${{ github.sha }}', ' ${{ github.sha }} ', '${{ github.ref }}', Bad('HEAD'), Bad('nope'), Bad('REFS/heads/fx/' + fx)],
        'path': [ABS, '', '.', 'sub', 'a/b/', './dot', '${{ github.workspace }}/abs', '${{ github.workspace }}', Bad('../out'), Bad('/tmp/mo-x')],
        'fetch-depth': [ABS, 1, '2', '${{ 5 }}', ' 1 ', '-1', '1.9', '${{ null }}', 'abc'],
        'fetch-tags': [ABS, False, True, 'TRUE', 'yes'],
        'filter': [ABS, '', 'blob:none', 'tree:0'],
        'sparse-checkout': [ABS, '', 'src', 'src\ndocs/deep\n', '/src/*.txt\n!/src/b.txt'],
        'sparse-checkout-cone-mode': [ABS, True, False, 'FALSE', ''],
        'clean': [ABS, True, False, 'TRUE', ''],
        'submodules': [ABS, '', False, True, 'Recursive'],
        'persist-credentials': [ABS, True, False, 'False', ''],
        'set-safe-directory': [ABS, True, False, ''],
        'show-progress': [ABS, False, 'nope'],
        'github-server-url': [ABS, '', 'https://github.com', 'https://github.com/'],
        'token': [ABS, '${{ github.token }}', Bad('')],
        'case': [ABS, Key('Fetch-Depth', 1), Key('SHOW-PROGRESS', True), Key('nosuch-input', 'x')],
    }


def co_dir(p):
    return {None: '.', '': '.', 'a/b/': 'a/b', './dot': 'dot'}.get(p, str(p).replace('${{ github.workspace }}/', '').replace('${{ github.workspace }}', '.'))


CO_PRE = {'keep': 'true', 'wipe': 'find "$GITHUB_WORKSPACE" -mindepth 1 -delete; rm -f ~/.gitconfig',
          'dirty': 'for d in . sub a/b dot abs; do [ -e "$d/.git" ] || continue; (cd "$d"; echo z >> README.md; echo n > new.txt; mkdir -p build; echo l > build/x.log; git checkout -q -b local-b 2>/dev/null; git tag loc 2>/dev/null; git config my.key v; true); done',
          'lock': 'for d in . sub a/b dot abs; do [ -e "$d/.git" ] || continue; touch "$d/.git/index.lock" "$d/.git/shallow.lock"; mkdir -p "$d/junk/.git"; echo j > "$d/junk/f"; done'}


def gen_co(n, seed):
    fx = f'mo-{n}'
    f = co_factors(fx)

    def skip(r):
        c = r.get('case')
        return isinstance(c, Key) and ((c.key == 'Fetch-Depth' and r.get('fetch-depth') is not ABS) or (c.key == 'SHOW-PROGRESS' and r.get('show-progress') is not ABS))
    rows, total = cover(f, seed, skip=skip)
    meta, jobs = {}, []
    for ji, ch in enumerate(chunks(rows, 10)):
        st = [boot(CO_PROBE)]
        for ci, r in enumerate(ch):
            cid = f'c{ji}_{ci}'
            meta[cid] = {k: v for k, v in r.items() if v is not ABS}
            if r['pre'] != 'keep':
                st.append(run('pre ' + cid, 'set +e\n' + CO_PRE[r['pre']] + '\ntrue'))
            st.append(step(cid, 'actions/checkout@' + r['ver'], withs(r, f, ('ver', 'pre'))))
            st.append(probe(cid, co_dir(r['path'])))
        jobs.append(job(f'j{ji}', st))
    y = f'name: {n}\non: push\npermissions:\n  contents: read\nenv:\n  FX: {fx}\njobs:\n' + ''.join(jobs)
    write(fx, {**CO_FILES, '.github/workflows/co.yml': y}, {'exec': ['src/run.sh']})
    plan(n, {'pairs': total, 'calls': len(rows), 'rows': meta})
    print(fx, 'pairs', total, 'calls', len(rows), 'jobs', len(jobs))


SETS = {'co2': lambda: gen_co('co2', 'co1')}

# ---------------------------------------------------------------- cache
CA_PROBE = r'''
id=$1; c=$2
say() { echo "DIFF::$id.$1=$2"; }
nz() { sed -e "s#${GITHUB_WORKSPACE}#WS#g" -e "s#${RUNNER_TEMP}#T#g" -e "s#$HOME#H#g" -e "s#${GITHUB_RUN_ID}#RUN#g"; }
say outcome "$C"
say out "$(jq -cS . <<<"$O" | nz)"
for r in "$GITHUB_WORKSPACE" "$HOME" "$RUNNER_TEMP"; do
  [ -e "$r/$c" ] || continue
  say "tree.$(nz <<<"$r")" "$(cd "$r"; find "$c" \( -type d -printf '%P/ ' \) -o \( -type l -printf '%P>%l ' \) -o -printf '%P:%s:%m ' | tr ' ' '\n' | sort | tr '\n' ' ')"
done
'''
CA_MK = r'''
mk() { mkdir -p "$1/$2/a" "$1/$2/b/deep" "$1/$2/empty"; echo one$3 > "$1/$2/a/one.txt"; echo two$3 > "$1/$2/b/two.txt"; echo skip > "$1/$2/b/skip.txt"; echo h > "$1/$2/b/deep/.hid"; echo '#!/bin/sh' > "$1/$2/top.sh"; chmod 755 "$1/$2/top.sh"; echo t$3 > "$1/$2/top.txt"; ln -sf a/one.txt "$1/$2/link"; }
'''
CA_PATHS = {
    'dir': '{c}', 'two': '{c}/a\n{c}/b', 'two-messy': '\n  {c}/a  \n\n# note\n{c}/b\n', 'dot': './{c}/a', 'glob': '{c}/*.txt', 'star2': '{c}/**',
    'neg': '{c}/**/*.txt\n!{c}/**/skip.txt', 'neg-blank': '{c}/**/*.txt\n!  {c}/**/skip.txt', 'home': '~/{c}', 'abs': '${{{{ github.workspace }}}}/{c}',
    'temp': '${{{{ runner.temp }}}}/{c}/a', 'slash': '{c}/b/', 'file': '{c}/top.txt', 'emptydir': '{c}/empty', 'link': '{c}/link', 'class': '{c}/[ab]/*.txt',
    'missing': '{c}/nothing', 'part': '{c}/nothing\n{c}/a', 'none': Bad(''), 'dots': Bad('{c}/a/../b'),
}
CA_VERS = ['v3', 'v4', 'v4.2.0', 'v5', 'v6']
PRE = 'mo-${{ github.run_id }}-'


def cpath(t, c):
    return CA_PATHS[t].format(c=c)


def gen_ca(n, seed):
    fx = f'mo-{n}'
    sf = {
        'ver': CA_VERS, 'kind': ['cache', 'save'], 'path': [Bad(p) if isbad(v) else p for p, v in CA_PATHS.items()],
        'key': ['plain', 'Upper', 'blanks', 'uni', 'num', 'slash', Bad('comma'), Bad('long'), Bad('empty')],
        'upload-chunk-size': [ABS, '', '1', '-5', 'abc', '1048576', '${{ 2.5 }}'],
        'enableCrossOsArchive': [ABS, True, 'TRUE', 'yes', '', Key('ENABLECROSSOSARCHIVE', True)],
        'save-always': [ABS, True, 'nope'],
        'extra': [ABS, Key('nosuch', 'x'), Key('LOOKUP-ONLY', True), Key('fail-on-cache-miss', 'false')],
    }
    keyt = {'plain': '{c}', 'Upper': '{c}-UPPER', 'blanks': '{c} b ', 'uni': '{c}-ä界', 'num': '{c}-${{{{ 0x10 }}}}-${{{{ true }}}}-${{{{ null }}}}', 'slash': '{c}/x[1]*?',
            'comma': '{c},x', 'long': '{c}' + 'k' * 520, 'empty': ''}

    def mkkey(t, c):
        return '' if t == 'empty' else PRE + keyt[t].format(c=c)
    srows, stot = cover(sf, seed + 's')
    meta, jobs, saved = {}, [], []
    for ji, ch in enumerate(chunks(srows, 12)):
        st = [boot(CA_PROBE)]
        for ci, r in enumerate(ch):
            c = f's{ji}_{ci}'
            meta[c] = {k: v for k, v in r.items() if v is not ABS}
            st.append(run('pre ' + c, CA_MK + f'for r in "$GITHUB_WORKSPACE" "$HOME" "$RUNNER_TEMP"; do mk "$r" {c}; done'))
            kv = [('path', cpath(r['path'], c)), ('key', mkkey(r['key'], c))] + withs(r, sf, ('ver', 'kind', 'path', 'key'))
            st.append(step(c, 'actions/cache' + ('/save' if r['kind'] == 'save' else '') + '@' + r['ver'], kv))
            st.append(probe(c, c))
            saved.append((c, r))
        jobs.append(job(f's{ji}', st))
    ns = len(jobs)
    good = [(c, r) for c, r in saved if not isbad(r['path']) and not isbad(r['key']) and r['path'] != 'missing']
    rf = {
        'ver': CA_VERS, 'kind': ['cache', 'restore'],
        'path': ['same', 'messy', 'comment', 'twice', 'dotted', 'trail', Bad('none'), Bad('dots')],
        'key': ['exact', 'case', 'prefix', 'miss', 'pad', Bad('comma'), Bad('empty')],
        'restore-keys': [ABS, '', 'exact', 'prefix', 'miss-then-prefix', 'messy', 'case', 'ten', Bad('comma'), Bad('eleven')],
        'lookup-only': [ABS, False, True, 'TRUE', 'yes', '', '${{ 1 }}'],
        'fail-on-cache-miss': [ABS, True, 'True', 'yes', '${{ null }}'],
        'enableCrossOsArchive': [ABS, True, '${{ 1 == 1 }}'],
        'save-always': [ABS, True],
        'have': ['none', 'old', 'file-in-place'],
        'extra': [ABS, Key('Nosuch', 'x'), Key('Upload-Chunk-Size', '5')],
    }
    rrows, rtot = cover(rf, seed + 'r')
    later = []
    for ji, ch in enumerate(chunks(rrows, 11)):
        st, end = [boot(CA_PROBE)], []
        for ci, r in enumerate(ch):
            c = f'r{ji}_{ci}'
            sc, sr = good[(ji * 11 + ci) % len(good)]
            m = {k: v for k, v in r.items() if v is not ABS}
            m['of'] = f'{sc} {sr["ver"]} {sr["kind"]} path={sr["path"]} key={sr["key"]} cross={sr["enableCrossOsArchive"]!r}'
            meta[c] = m
            p0 = cpath(sr['path'], sc)
            ls = [x for x in p0.split('\n') if x.strip()]
            p = {'same': p0, 'messy': '\n\n'.join('  ' + x.strip() + ' ' for x in ls) + '\n', 'comment': p0.rstrip('\n') + '\n# other', 'twice': '\n'.join(ls + ls[-1:]),
                 'dotted': '\n'.join('./' + x.strip() if x[0] not in '~$!#. ' else x for x in ls), 'trail': '\n'.join(x.strip().rstrip('/') + '/' for x in ls),
                 'none': ' ', 'dots': ls[0].strip() + '/../x'}[r['path']]
            k0 = mkkey(sr['key'], sc)
            miss = PRE + 'miss-' + c
            k = {'exact': k0, 'case': k0.replace('mo-', 'MO-'), 'prefix': PRE + sc[:-1], 'miss': miss, 'pad': '  ' + k0 + '\t', 'comma': miss + ',b', 'empty': '  '}[r['key']]
            pf = PRE + sc
            rk = {None: ABS, '': '', 'exact': k0, 'prefix': pf, 'miss-then-prefix': f'{PRE}zz\n{pf}', 'messy': f'\n   {pf}  \n\n', 'case': pf.replace('mo-', 'Mo-'),
                  'ten': '\n'.join([f'{PRE}n{i}' for i in range(8)] + [pf]), 'comma': pf + '\na,b', 'eleven': '\n'.join([f'{PRE}n{i}' for i in range(9)] + [pf])}[r['restore-keys']]
            have = {'none': 'true', 'old': f'for r in "$GITHUB_WORKSPACE" "$HOME" "$RUNNER_TEMP"; do mk "$r" {sc} old; echo extra > "$r/{sc}/a/extra.txt"; done',
                    'file-in-place': f'mkdir -p {sc}; echo f > {sc}/x; mkdir -p {sc}/top.txt ~/{sc}'}[r['have']]
            st.append(run('pre ' + c, CA_MK + f'for r in "$GITHUB_WORKSPACE" "$HOME" "$RUNNER_TEMP"; do rm -rf -- "${{r:?}}/{sc}"; done\n' + have))
            kv = [('path', p), ('key', k)] + ([('restore-keys', rk)] if rk is not ABS else []) + withs(r, rf, ('ver', 'kind', 'path', 'key', 'restore-keys', 'have'))
            st.append(step(c, 'actions/cache' + ('/restore' if r['kind'] == 'restore' else '') + '@' + r['ver'], kv))
            st.append(probe(c, sc))
            if r['kind'] == 'cache' and not isbad(r['path']):
                later.append((c, p, k, r))
                end.append(sc)
        st.append(run('fill', CA_MK + ''.join(f'rm -rf -- {s} ~/{s} "$RUNNER_TEMP/{s}"; for r in "$GITHUB_WORKSPACE" "$HOME" "$RUNNER_TEMP"; do mk "$r" {s} new; done\n' for s in dict.fromkeys(end))))
        jobs.append(job(f'r{ji}', st, '[' + ', '.join(f's{i}' for i in range(ns)) + ']'))
    nr = len(jobs)
    # what the post steps saved
    for ji, ch in enumerate(chunks([(c, cpath(r['path'], c), mkkey(r['key'], c)) for c, r in saved] + [(c, p, k) for c, p, k, _ in later], 40)):
        st = [boot(CA_PROBE)]
        for c, p, k in ch:
            cid = 'p' + c
            if not k.strip() or not p.strip():
                continue
            meta[cid] = dict(meta[c], look=c)
            st.append(step(cid, 'actions/cache/restore@v5', [('path', p), ('key', k), ('lookup-only', True)]))
            st.append(probe(cid, 'nothing'))
        jobs.append(job(f'p{ji}', st, '[' + ', '.join([f's{i}' for i in range(ns)] + [f'r{i}' for i in range(nr - ns)]) + ']'))
    y = f'name: {n}\non: push\npermissions:\n  contents: read\njobs:\n' + ''.join(jobs)
    write(fx, {'README.md': 'mo\n', '.github/workflows/ca.yml': y})
    plan(n, {'pairs': stot + rtot, 'calls': len(meta), 'rows': meta})
    print(fx, 'pairs', stot + rtot, 'calls', len(srows), len(rrows), len(meta), 'jobs', len(jobs))


SETS['ca1'] = lambda: gen_ca('ca1', 'ca1')

# ---------------------------------------------------------------- artifacts
AR_PROBE = r'''
id=$1; d=${2:-}
say() { echo "DIFF::$id.$1=$2"; }
nz() { sed -e "s#${GITHUB_WORKSPACE}#WS#g" -e "s#${RUNNER_TEMP}#T#g" -e "s#$HOME#H#g" -e "s#${GITHUB_RUN_ID}#RUN#g" -e 's#artifacts/[0-9]*#artifacts/N#' -e 's#"artifact-id":"[0-9][0-9]*"#"artifact-id":"N"#' -e 's#"artifact-digest":"\(sha256:\)\?[0-9a-f]\{64\}"#"artifact-digest":"\1D"#'; }
say outcome "$C"
say out "$(jq -cS . <<<"$O" | nz)"
[ -n "$d" ] || exit 0
eval "d=$d"
[ -e "$d" ] || { say nodir 1; exit 0; }
say tree "$(cd "$d"; find . \( -type d -printf '%P/ ' \) -o \( -type l -printf '%P>%l ' \) -o -printf '%P:%s:%m ' | tr ' ' '\n' | sort | grep -vE '^\.git/|^/$|^$' | tr '\n' ' ')"
'''
AR_MK = r'''
mk() { mkdir -p "$1/$2/a" "$1/$2/b/deep" "$1/$2/.dot" "$1/$2/empty"; echo one$3 > "$1/$2/a/one.txt"; echo two$3 > "$1/$2/b/two.txt"; echo skip > "$1/$2/b/skip.txt"; echo h > "$1/$2/b/deep/.hid"; echo d > "$1/$2/.dot/in.txt"; echo '#!/bin/sh' > "$1/$2/top.sh"; chmod 755 "$1/$2/top.sh"; echo t$3 > "$1/$2/top.txt"; ln -sf a/one.txt "$1/$2/link"; }
'''
UP_PATHS = {
    'dir': '{c}', 'file': '{c}/top.txt', 'glob': '{c}/*.txt', 'star2': '{c}/**', 'two': '{c}/a\n{c}/b', 'files2': '{c}/top.txt\n{c}/a/one.txt', 'neg': '{c}/**\n!{c}/b/**',
    'home': '~/{c}/a', 'temp': '${{{{ runner.temp }}}}/{c}', 'mix': '{c}/a\n${{{{ runner.temp }}}}/{c}/b', 'slash': '{c}/b/', 'hidden': '{c}/.dot', 'link': '{c}/link', 'comment': '# x\n  {c}/a  \n',
    'missing': '{c}/nothing', 'emptydir': '{c}/empty', 'abs': '${{{{ github.workspace }}}}/{c}/a', 'dotdir': './{c}/b', 'none': Bad(''), 'dots': Bad('{c}/a/../b'),
}


def gen_up(n, seed):
    fx = f'mo-{n}'
    f = {
        'ver': ['v4', 'v4.0.0', 'v4.3.6', 'v5', 'v7'],
        'name': ['norm', 'blanks', 'expr', 'dot', ABS, Bad('empty'), Bad('sl/ash')],
        'path': [Bad(p) if isbad(v) else p for p, v in UP_PATHS.items()],
        'if-no-files-found': [ABS, 'warn', 'error', 'ignore', 'Error', ''],
        'retention-days': [ABS, 1, '', '0', 'abc', '1.9', Bad('-1')],
        'compression-level': [ABS, 0, ' 9 ', '', 'abc', '-1', Bad('10')],
        'overwrite': [ABS, True, 'TRUE', '${{ false }}', Bad('yes'), Bad('')],
        'include-hidden-files': [ABS, True, False, Key('INCLUDE-Hidden-files', True), Bad('1')],
        'archive': [ABS, True, 'False', Bad('no')],
        'first': ['no', 'yes'],
        'extra': [ABS, Key('nosuch', 'x'), Key('pattern', '*')],
    }
    rows, tot = cover(f, seed)
    rows.sort(key=lambda r: r['name'] is not ABS)
    meta, jobs = {}, []
    for ji, ch in enumerate(chunks(rows, 10)):
        st = [boot(AR_PROBE)]
        for ci, r in enumerate(ch):
            c = f'u{ji}_{ci}'
            meta[c] = {k: v for k, v in r.items() if v is not ABS}
            nm = {'norm': c, 'blanks': f'  {c} x ', 'expr': c + '-${{ 0x1F }}-${{ null }}', 'dot': f'.{c}.', None: 'artifact', 'empty': '', 'sl/ash': c + '/b'}[r['name']]
            st.append(run('pre ' + c, AR_MK + f'for r in "$GITHUB_WORKSPACE" "$HOME" "$RUNNER_TEMP"; do mk "$r" {c}; done; echo first > {c}.first'))
            if r['first'] == 'yes' and not isbad(r['name']) and r['name'] is not ABS:
                st.append(step('f' + c, 'actions/upload-artifact@v4', [('name', nm), ('path', c + '.first')]))
            kv = ([('name', nm)] if r['name'] is not ABS else []) + [('path', UP_PATHS[r['path']].format(c=c))] + withs(r, f, ('ver', 'name', 'path', 'first'))
            st.append(step(c, 'actions/upload-artifact@' + r['ver'], kv))
            st.append(probe(c, "''"))
            pat = {'norm': c, 'blanks': c + ' x', 'expr': c + '-31-', 'dot': f'.{c}.', None: 'artifact', 'empty': c, 'sl/ash': c}[r['name']]
            st.append(step('d' + c, 'actions/download-artifact@v5', [('name', pat), ('path', 'got/' + c)]))
            st.append(probe('d' + c, 'got/' + c))
            meta['d' + c] = dict(meta[c], look=c)
            if r['archive'] == 'False' and r['ver'] == 'v7':
                st.append(step('e' + c, 'actions/download-artifact@v8', [('pattern', '*' if False else UP_PATHS[r['path']].format(c=c).split('/')[-1].strip() or 'none'), ('path', 'got2/' + c)]))
                st.append(probe('e' + c, 'got2/' + c))
                meta['e' + c] = dict(meta[c], look=c)
        jobs.append(job(f'u{ji}', st))
    y = f'name: {n}\non: push\npermissions:\n  contents: read\njobs:\n' + ''.join(jobs)
    # --- download and merge, in a run of their own
    df = {
        'ver': ['v4', 'v4.0.0', 'v4.2.1', 'v5', 'v7', 'v8'],
        'name': [ABS, '', 'dl-a', ' dl-b ', Bad('DL-A'), Bad('nope')],
        'pattern': [ABS, '', 'dl-*', '*', 'none-*', 'dl-{a,b}', '!dl-*', 'dl-[a]'],
        'artifact-ids': [ABS, '', 'A', ' A , B ,', 'O,O', Bad('abc'), Bad('999')],
        'merge-multiple': [ABS, True, 'TRUE', 'false', Bad('yes'), Bad('')],
        'path': [ABS, '', 'out', './out/x/', 'q/../out', '~/mo-dl', '~mo-dl', '${{ runner.temp }}/mo-dl', '${{ github.workspace }}/out'],
        'github-token': [ABS, '${{ github.token }}', ''],
        'run-id': [ABS, '${{ github.run_id }}', '', Bad('x')],
        'repository': [ABS, '${{ github.repository }}', '', 'SankalphS/LCI-difftest'],
        'digest-mismatch': [ABS, 'warn', '', Bad('WARN')],
        'skip-decompress': [ABS, False, 'FALSE'],
        'extra': [ABS, Key('nosuch', 'x'), Key('Merge-Multiple', True)],
        'have': ['no', 'old'],
    }

    def skip(r):
        e = r.get('extra')
        return (isinstance(e, Key) and e.key == 'Merge-Multiple' and r.get('merge-multiple') is not ABS and 'merge-multiple' in r) or (
            r.get('name') in ('dl-a', ' dl-b ') and r.get('artifact-ids') not in (ABS, ''))
    drows, dtot = cover(df, seed + 'd', skip=skip)
    up = [boot(AR_PROBE), run('mk', AR_MK + 'mk . x; mkdir -p y; echo b > y/bee.txt; echo z > zed.bin'),
          step('a', 'actions/upload-artifact@v4', [('name', 'dl-a'), ('path', 'x'), ('include-hidden-files', True)]),
          step('b', 'actions/upload-artifact@v5', [('name', 'dl-b'), ('path', 'y')]),
          step('o', 'actions/upload-artifact@v4', [('name', 'other'), ('path', 'zed.bin')])]
    j2 = [job('up', up, extra='    outputs:\n      a: ${{ steps.a.outputs.artifact-id }}\n      b: ${{ steps.b.outputs.artifact-id }}\n      o: ${{ steps.o.outputs.artifact-id }}\n')]
    ids = {'A': '${{ needs.up.outputs.a }}', ' A , B ,': ' ${{ needs.up.outputs.a }} , ${{ needs.up.outputs.b }} ,', 'O,O': '${{ needs.up.outputs.o }},${{ needs.up.outputs.o }}'}
    for ji, ch in enumerate(chunks(drows, 12)):
        st = [boot(AR_PROBE)]
        for ci, r in enumerate(ch):
            c = f'd{ji}_{ci}'
            meta[c] = {k: v for k, v in r.items() if v is not ABS}
            have = 'mkdir -p out/a out/dl-a; echo OLD > out/a/one.txt; echo OLD > out/keep.txt; echo OLD > out/dl-a/k; ' if r['have'] == 'old' else ''
            st.append(run('pre ' + c, 'find "$GITHUB_WORKSPACE" -mindepth 1 -delete; rm -rf -- ~/mo-dl ~mo-dl "${HOME:?}mo-dl" "$RUNNER_TEMP/mo-dl"\n' + have + 'true'))
            kv = [(k, ids.get(v, v) if k == 'artifact-ids' else v) for k, v in withs(r, df, ('ver', 'have'))]
            st.append(step(c, 'actions/download-artifact@' + r['ver'], kv))
            st.append(probe(c, {None: '.', '': '.', './out/x/': 'out/x', 'q/../out': 'out', '~/mo-dl': "'$HOME/mo-dl'", '~mo-dl': "'${HOME}mo-dl'", '${{ runner.temp }}/mo-dl': "'$RUNNER_TEMP/mo-dl'",
                                    '${{ github.workspace }}/out': 'out'}.get(r['path'], r['path'])))
        j2.append(job(f'd{ji}', st, 'up'))
    mf = {
        'ver': ['v4', 'v4.3.6', 'v5', 'v7'],
        'name': ['norm', 'same', ABS, Bad('empty'), Bad('a:b')],
        'pattern': ['two', 'one', 'brace', Bad('nomatch'), Bad('empty')],
        'separate-directories': [ABS, True, 'FALSE', Bad('')],
        'delete-merged': [ABS, True, 'True', Bad('0')],
        'include-hidden-files': [ABS, True, Bad('y')],
        'retention-days': [ABS, 1, '', 'x'], 'compression-level': [ABS, 0, '', 'x', Bad('99')],
        'extra': [ABS, Key('nosuch', 'x'), Key('overwrite', True)],
    }
    mrows, mtot = cover(mf, seed + 'm')
    mrows.sort(key=lambda r: r['name'] is not ABS)
    for ji, ch in enumerate(chunks(mrows, 7)):
        st = [boot(AR_PROBE)]
        for ci, r in enumerate(ch):
            c = f'm{ji}_{ci}'
            meta[c] = {k: v for k, v in r.items() if v is not ABS}
            st.append(run('pre ' + c, AR_MK + f'mk . {c}; mkdir -p {c}y/.dot; echo b > {c}y/bee.txt; echo d > {c}y/.dot/b.txt'))
            for z, p in (('a', c), ('b', c + 'y')):
                st.append(step(c + z, 'actions/upload-artifact@v4', [('name', f'{c}-{z}'), ('path', p), ('include-hidden-files', True)]))
            kv = [('pattern', {'two': f'{c}-*', 'one': f'{c}-a', 'brace': f'{c}-{{a,b}}', 'nomatch': f'{c}-z*', 'empty': ''}[r['pattern']])]
            if r['name'] is not ABS:
                kv.append(('name', {'norm': c + 'M', 'same': f'{c}-a', 'empty': '', 'a:b': f'{c}:b'}[r['name']]))
            st.append(step(c, 'actions/upload-artifact/merge@' + r['ver'], kv + withs(r, mf, ('ver', 'name', 'pattern'))))
            st.append(probe(c, "''"))
            nm = {'norm': c + 'M', 'same': f'{c}-a', None: 'merged-artifacts'}.get(r['name'], c + 'M')
            for z, k, v in (('g', 'name', nm), ('h', 'pattern', f'{c}*')):
                st.append(step(z + c, 'actions/download-artifact@v4', [(k, v), ('path', f'got/{z}{c}')]))
                st.append(probe(z + c, f'got/{z}{c}'))
                meta[z + c] = dict(meta[c], look=c)
        j2.append(job(f'm{ji}', st, 'up'))
    y2 = f'name: {n}-dl\non: push\npermissions:\n  contents: read\n  actions: read\njobs:\n' + ''.join(j2)
    write(fx, {'README.md': 'mo\n', '.github/workflows/up.yml': y, '.github/workflows/dl.yml': y2})
    plan(n, {'pairs': tot + dtot + mtot, 'calls': len(meta), 'rows': meta})
    print(fx, 'pairs', tot, dtot, mtot, 'calls', len(rows), len(drows), len(mrows), len(meta), 'jobs', len(jobs), len(j2))


SETS['ar1'] = lambda: gen_up('ar1', 'ar1')
# ---------------------------------------------------------------- setup-*
SU_PROBE = r'''
id=$1; tool=$2; how=$3
say() { echo "DIFF::$id.$1=$2"; }
nz() { sed -E -e "s#${GITHUB_WORKSPACE}#WS#g" -e "s#${RUNNER_TEMP}#T#g" -e "s#/home/runner|$HOME#H#g" -e 's#[0-9a-f]{8}-[0-9a-f-]{27}#UUID#g' -e 's#[0-9a-f]{64}#HASH#g'; }
say outcome "$C"
say out "$(jq -cS . <<<"$O" | nz)"
env | grep -E "$how" | grep -v '^PATH=' | LC_ALL=C sort > "$RUNNER_TEMP/env.new"
say env "$(comm -13 "$RUNNER_TEMP/env.old" "$RUNNER_TEMP/env.new" | nz | tr '\n' ';')"
say unset "$(comm -23 <(cut -d= -f1 "$RUNNER_TEMP/env.old" | sort) <(cut -d= -f1 "$RUNNER_TEMP/env.new" | sort) | tr '\n' ' ')"
say npath "$(( $(tr ':' '\n' <<<"$PATH" | wc -l) - $(cat "$RUNNER_TEMP/path.old") ))"
say tool "$($tool 2>&1 | grep -v 'Picked up' | head -1 | nz)"
[ -n "${4:-}" ] && bash -c "$4" 2>&1 | nz | while IFS= read -r l; do say x "$l"; done
exit 0
'''
SU_PRE = r'''find "${GITHUB_WORKSPACE:?}" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf -- {} +
env | grep -E '{how}' | grep -v '^PATH=' | LC_ALL=C sort > "$RUNNER_TEMP/env.old"; tr ':' '\n' <<<"$PATH" | wc -l > "$RUNNER_TEMP/path.old"
'''


def gen_su(n, tool, factors, vercmd, how, repo, per=9, extra='', reset='', skip=lambda r: False, xtra_job='', uses=None, first=''):
    fx = f'mo-{n}'
    rows, tot = cover(factors, n, skip=skip)
    meta, jobs = {}, []
    for ji, ch in enumerate(chunks(rows, per)):
        st = [boot(SU_PROBE)] + ([first] if first else [])
        for ci, r in enumerate(ch):
            c = f'{n[0]}{ji}_{ci}'
            meta[c] = {k: v for k, v in r.items() if v is not ABS}
            st.append(run('pre ' + c, SU_PRE.replace('{how}', how) + reset + repo + f'\nfiles {r["repo"]}'))
            st.append(step(c, (uses or f'actions/setup-{tool}') + '@' + r['ver'], withs(r, factors, ('ver', 'repo'))))
            st.append(run('p ' + c, f"bash \"$RUNNER_TEMP/p.sh\" {c} '{vercmd}' '{how}' '{extra}'", {'O': '${{ toJSON(steps.%s.outputs) }}' % c, 'C': '${{ steps.%s.outcome }}' % c}))
        jobs.append(job(f'{n[0]}{ji}', st))
    y = f'name: {n}\non: push\npermissions:\n  contents: read\njobs:\n' + ''.join(jobs)
    write(fx, {'README.md': 'mo\n', '.github/workflows/su.yml': y})
    plan(n, {'pairs': tot, 'calls': len(rows), 'rows': meta})
    print(fx, 'pairs', tot, 'calls', len(rows), 'jobs', len(jobs))


def bad(*xs):
    return [Bad(x) for x in xs]


BOOL = [ABS, True, False, 'TRUE', Bad('yes'), Bad('')]
LAX = [ABS, True, False, 'TRUE', 'yes', '']
TOKEN = [ABS, Bad('')]
TYPO = [ABS, Key('nosuch-input', 'x')]

SU = {}
SU['nd1'] = dict(tool='node', vercmd='node -p process.versions.node.split(".")[0]', how='^(NODE|NPM|npm|COREPACK|YARN)', per=10,
    extra='for f in ${NPM_CONFIG_USERCONFIG:-/nofile} .npmrc; do [ -f $f ] && sed s/^/npmrc:/ $f | tr "\\n" ";"; done; echo',
    reset='rm -f "$RUNNER_TEMP/.npmrc"\n',
    repo=r'''files() {
mkdir -p f sub; echo '{"name":"a","version":"1.0.0","lockfileVersion":3,"packages":{}}' > sub/package-lock.json
printf '22\n' > .nvmrc; printf 'v22\n# c\n' > f/.nvmrc; printf ' lts/jod \n' > .node-version; printf 'python 3.1\nnodejs 22.12.0\n' > .tool-versions
printf '{"name":"b","volta":{"node":"22.12.0"},"engines":{"node":">=18"}}' > sub/package.json
printf '{"name":"b","devEngines":{"runtime":{"name":"node","version":"^22.0.0"}},"engines":{"node":"20"}}' > f/package.json
pm=; case $1 in pmnpm) pm=',"packageManager":"npm@10.9.0"';; pmyarn) pm=',"packageManager":"yarn@1.22.22"';; devnpm) pm=',"devEngines":{"packageManager":{"name":"npm","onFail":"ignore"}}';; esac
[ $1 = none ] || printf '{"name":"a","version":"1.0.0","engines":{"node":"22.x"}%s}' "$pm" > package.json
[ $1 = none ] || [ $1 = nolock ] || cp sub/package-lock.json package-lock.json
[ $1 = pmyarn ] && printf '# yarn lockfile v1\n' > yarn.lock; true; }''',
    factors={
        'ver': ['v3', 'v4', 'v5', 'v6', 'v7'], 'repo': ['lock', 'none', 'nolock', 'pmnpm', 'pmyarn', 'devnpm'],
        'node-version': [ABS, '', '22', 22, 'v22', '22.x', 'lts/jod', '>=22 <23', ' 22 ', '${{ 0x16 }}', '${{ null }}', Bad('nope'), Bad('22.1000'), Bad('${{ true }}'), Bad('LTS/Jod')],
        'node-version-file': [ABS, '', '.nvmrc', './f/.nvmrc', '.node-version', '.tool-versions', 'package.json', 'sub/package.json', 'f/package.json', '${{ github.workspace }}/.nvmrc', Bad('missing'), Bad('f')],
        'check-latest': LAX, 'architecture': [ABS, '', 'x64', 'X64', Bad('nope')],
        'cache': [ABS, '', 'npm', ' npm ', 'yarn', Bad('NPM'), Bad('true')],
        'cache-dependency-path': [ABS, '', 'package-lock.json', 'sub/*.json', 'nofile\nsub/package-lock.json', '**/package-lock.json', Bad('nofile')],
        'package-manager-cache': [ABS, True, False, 'FALSE', ''],
        'registry-url': [ABS, '', 'https://registry.npmjs.org', 'https://npm.pkg.github.com/', Bad('nope')], 'scope': [ABS, '', '@Foo', 'foo'],
        'always-auth': [ABS, True, 'x'], 'token': TOKEN, 'mirror': [ABS, ''], 'typo': TYPO,
    })
SU['py1'] = dict(tool='python', vercmd='python -c "import sys;print(sys.version_info[:2])"', how='^(PY|python|Python|PIP|PKG_CONFIG|LD_LIB)', per=9,
    extra='python3 -c "import sys;print(sys.version_info[:2])"; python -c "import wheel_nope" 2>/dev/null; python -m pip list 2>/dev/null | grep -i ^six',
    repo=r'''files() {
mkdir -p f sub; printf '3.13\n' > .python-version; printf '# c\n3.13.1\n3.12\n' > f/.python-version; printf '[project]\nname="a"\nversion="1"\nrequires-python = ">=3.13,<3.14"\n' > pyproject.toml
printf '[tool.poetry.dependencies]\npython = "^3.13"\n' > f/pyproject.toml; printf 'nodejs 1\npython 3.13.2\n' > .tool-versions; printf '[requires]\npython_version = "3.13"\n' > Pipfile; printf '3.13' > f/any.txt
[ $1 = req ] && echo '' > requirements.txt; [ $1 = sub ] && echo '' > sub/requirements-dev.txt; [ $1 = noproj ] && rm pyproject.toml .python-version; true; }''',
    factors={
        'ver': ['v4', 'v4.0.0', 'v5', 'v6', 'v7'], 'repo': ['req', 'sub', 'none', 'noproj'],
        'python-version': [ABS, '', '3.13', '${{ 3.13 }}', '3.13.x', '>=3.13 <3.14', ' 3.13 ', '3.12\n3.13', '~3.13.0', '${{ null }}', Bad('nope'), Bad('3.13.99'), Bad('Python 3.13')],
        'python-version-file': [ABS, '', '.python-version', 'f/.python-version', 'pyproject.toml', 'f/pyproject.toml', '.tool-versions', 'Pipfile', 'f/any.txt', Bad('missing'), Bad('f')],
        'check-latest': BOOL, 'architecture': [ABS, '', 'x64', 'X64', Bad('nope')], 'update-environment': [ABS, True, False, 'FALSE', Bad('no'), Bad('')],
        'allow-prereleases': BOOL, 'freethreaded': [ABS, False, 'FALSE', Bad('')], 'cache': [ABS, '', 'pip', ' pip ', Bad('Pip'), Bad('conda')],
        'cache-dependency-path': [ABS, '', 'requirements.txt', '**/requirements*.txt', 'nofile\nsub/*.txt', Bad('nofile')],
        'pip-version': [ABS, '', Bad('x')], 'pip-install': [ABS, '', '--dry-run six', Bad('nosuchpkg-mo==99')], 'token': TOKEN, 'mirror': [ABS, Bad('')], 'typo': TYPO,
    })
SU['go1'] = dict(tool='go', vercmd='go env GOVERSION', how='^(GO|CGO)', per=9, extra='go env GOROOT GOFLAGS GOTOOLCHAIN | tail -2 | tr "\\n" ";"; echo; ls -d ~/go/bin 2>/dev/null | wc -l',
    repo=r'''files() {
mkdir -p f sub; printf 'module x\n\ngo 1.27\n' > sub/go.mod; printf 'module x\n\ngo 1.27\n\ntoolchain go1.27.5\n' > f/go.mod; printf 'go 1.27\n\nuse ./sub\n' > f/go.work; printf ' 1.27 \n' > .go-version; printf 'golang 1.27.5\n' > .tool-versions; echo 1.27 > f/any
[ $1 = none ] || printf 'module x\n\ngo 1.27\n' > go.mod; [ $1 = sum ] && : > go.sum; [ $1 = sub ] && : > sub/go.sum; true; }''',
    factors={
        'ver': ['v3', 'v4', 'v5', 'v6', 'v7'], 'repo': ['mod', 'sum', 'none', 'sub'],
        'go-version': [ABS, '', '1.27', '${{ 1.27 }}', '1.27.x', '^1.27.0', '>=1.27.0 <1.28', ' 1.27 ', '1.27.5', '${{ null }}', Bad('nope'), Bad('1.27.99'), Bad('Stable'), Bad('go1.27')],
        'go-version-file': [ABS, '', 'go.mod', 'f/go.mod', 'f/go.work', '.go-version', '.tool-versions', 'f/any', '${{ github.workspace }}/go.mod', Bad('missing'), Bad('f')],
        'check-latest': BOOL, 'architecture': [ABS, '', 'x64', 'amd64', 'X64', Bad('nope')], 'cache': BOOL,
        'cache-dependency-path': [ABS, '', 'go.sum', 'sub/go.sum', '**/go.sum', 'nofile\ngo.mod', Bad('nofile')], 'token': TOKEN, 'go-download-base-url': [ABS, ''], 'typo': TYPO,
    })
SU['jv1'] = dict(tool='java', vercmd='java -version', how='^(JAVA|MAVEN|GPG|GRADLE)', per=9,
    extra='for f in $(find ~/.m2 "$GITHUB_WORKSPACE" -name "settings.xml" -o -name toolchains.xml 2>/dev/null | sort); do echo "$f $(tr -d " \\n" < $f)"; done; ls -d ~/.gnupg 2>/dev/null',
    reset='rm -f ~/.m2/settings.xml ~/.m2/toolchains.xml\n',
    repo=r'''files() {
mkdir -p f sub; echo 21 > .java-version; echo 'temurin-21.0' > f/.java-version; echo 'java=21.0.4-tem' > .sdkmanrc; printf 'java temurin-21.0.4+7.0.LTS\n' > .tool-versions; echo ' 21 ' > f/any
[ $1 = pom ] && echo '<project><properties><java.version>21</java.version></properties></project>' > pom.xml; [ $1 = gradle ] && : > build.gradle; [ $1 = sub ] && echo '<project/>' > sub/pom.xml; true; }''',
    factors={
        'ver': ['v3', 'v4', 'v5', 'v6'], 'repo': ['pom', 'gradle', 'none', 'sub'],
        'distribution': ['temurin', 'temurin', 'Temurin', ' temurin ', 'adopt', Bad(''), Bad('nope'), ABS],
        'java-version': [ABS, '', 21, '21', '21.0', '21.x', '>=21 <22', ' 21 ', '17\n21', '${{ null }}', Bad('nope'), Bad('21.99'), Bad('1.8.x.1')],
        'java-version-file': [ABS, '', '.java-version', 'f/.java-version', '.sdkmanrc', '.tool-versions', 'pom.xml', 'f/any', Bad('missing')],
        'java-package': [ABS, '', 'jdk', 'JDK', Bad('nope')], 'architecture': [ABS, '', 'x64', 'X64', Bad('nope')], 'check-latest': LAX, 'set-default': [ABS, True, False, 'FALSE', ''],
        'server-id': [ABS, '', 'My<id>'], 'server-username': [ABS, '', 'U_X'], 'server-password': [ABS, 'P_X'], 'settings-path': [ABS, '', '${{ github.workspace }}/f'], 'overwrite-settings': LAX,
        'gpg-passphrase': [ABS, '', 'G_X'], 'cache': [ABS, '', 'maven', 'gradle', ' maven ', Bad('Maven'), Bad('nope')], 'cache-dependency-path': [ABS, '', 'sub/pom.xml', '**/pom.xml', Bad('nofile')],
        'mvn-toolchain-id': [ABS, '', 'tc1'], 'mvn-toolchain-vendor': [ABS, 'V'], 'job-status': [ABS, 'x'], 'token': TOKEN, 'typo': TYPO,
    })
SU['uv1'] = dict(tool='uv', uses='astral-sh/setup-uv', vercmd='uv --version', how='^(UV|VIRTUAL|PY)', per=8, extra='ls -d .venv f/.venv v2 2>/dev/null; command -v python | grep -c venv',
    repo=r'''files() {
mkdir -p f sub; printf '[project]\nname="a"\nversion="1"\nrequires-python=">=3.12"\n[tool.uv]\nrequired-version = ">=0.11"\n' > f/pyproject.toml; printf 'required-version = "0.11.32"\n' > f/uv.toml; printf 'uv 0.11.32\npython 3.13\n' > f/.tool-versions; printf 'uv==0.11.32\n' > f/requirements.txt
[ $1 = proj ] && cp f/pyproject.toml .; [ $1 = req ] && cp f/requirements.txt .; [ $1 = pyv ] && echo 3.13 > .python-version; true; }''',
    factors={
        'ver': ['v5.4.2', 'v6', 'v7', 'v10.4.2'], 'repo': ['none', 'proj', 'req', 'pyv'],
        'version': [ABS, '', '0.11.32', ' 0.11.32 ', '0.11.x', '>=0.11.32 <0.12', 'latest', Bad('nope'), Bad('0.11.999'), Bad('Latest')],
        'version-file': [ABS, '', 'f/pyproject.toml', 'f/uv.toml', 'f/.tool-versions', 'f/requirements.txt', Bad('missing')],
        'python-version': [ABS, '', '3.13', '${{ 3.13 }}', ' 3.13 '], 'activate-environment': [ABS, True, False, 'TRUE', Bad('yes'), Bad('')],
        'working-directory': [ABS, 'f', './f/', Bad('missing')], 'venv-path': [ABS, '', 'v2'],
        'enable-cache': [ABS, 'auto', True, False, 'TRUE', Bad(''), Bad('yes')], 'cache-dependency-glob': [ABS, '', 'f/uv.toml', 'nofile', '**/pyproject.toml\nf/*.txt'],
        'restore-cache': [ABS, True, False, Bad('')], 'save-cache': [ABS, True, False, Bad('')], 'cache-suffix': [ABS, '', 'sfx'], 'cache-local-path': [ABS, '', 'cc', '${{ runner.temp }}/uvc'],
        'prune-cache': [ABS, True, Bad('')], 'ignore-empty-workdir': [ABS, True, 'x'], 'ignore-nothing-to-cache': [ABS, True, ''],
        'tool-dir': [ABS, '', 'td', '~/td2'], 'tool-bin-dir': [ABS, '', 'tb', '~/tb2'], 'add-problem-matchers': [ABS, False, 'x', ''], 'resolution-strategy': [ABS, 'highest', 'lowest', Bad('Highest'), Bad('')],
        'no-project': [ABS, True, ''], 'quiet': [ABS, True, 'x'], 'checksum': [ABS, '', Bad('abc')], 'github-token': TOKEN, 'typo': TYPO,
    })
SU['dn1'] = dict(tool='dotnet', vercmd='dotnet --version', how='^(DOTNET|NUGET)', per=8, extra='for f in ../nuget.config nuget.config; do [ -f $f ] && echo "$f $(tr -d " \\r\\n" < $f)"; done; dotnet --list-sdks | cut -d. -f1 | sort -u | tr "\\n" " "',
    reset='rm -f ../nuget.config ../NuGet.Config\n',
    repo=r'''files() {
mkdir -p f sub; printf '{"sdk":{"version":"10.0.100","rollForward":"latestFeature"}}' > f/global.json; printf '{"sdk":{"version":"10.0.100"}}' > sub/global.json; printf '<configuration/>' > f/nuget.config
[ $1 = gj ] && cp f/global.json .; [ $1 = lock ] && printf '{"version":1,"dependencies":{}}' > packages.lock.json; true; }''',
    factors={
        'ver': ['v4', 'v5', 'v6'], 'repo': ['none', 'gj', 'lock'],
        'dotnet-version': [ABS, '', '10.0.x', '10', '10.x', '10.0', ' 10.0.x ', '${{ 10 }}', '10.0.x\n10.0.x', Bad('nope'), Bad('10.0.999'), Bad('latest')],
        'dotnet-quality': [ABS, '', 'ga', 'GA', 'signed', Bad('nope')], 'global-json-file': [ABS, '', 'f/global.json', 'sub/global.json', Bad('missing')],
        'cache': [ABS, True, False, 'TRUE', Bad(''), Bad('yes')], 'cache-dependency-path': [ABS, '', 'packages.lock.json', '**/packages.lock.json', Bad('nofile')],
        'source-url': [ABS, '', 'https://nuget.pkg.github.com/sankalphs/index.json'], 'owner': [ABS, 'own'], 'config-file': [ABS, '', 'f/nuget.config', Bad('missing')], 'typo': TYPO,
    })
SU['bn1'] = dict(tool='bun', uses='oven-sh/setup-bun', vercmd='bun --version', how='^(BUN|NPM|npm)', per=8, extra='for f in .npmrc bunfig.toml ~/.npmrc ~/.bunfig.toml; do [ -f $f ] && echo "$f $(tr "\\n" ";" < $f)"; done',
    reset='rm -f ~/.npmrc ~/.bunfig.toml\n',
    repo=r'''files() {
mkdir -p f; echo 1.3.0 > .bun-version; printf 'bun 1.3.0\n' > .tool-versions; printf '{"packageManager":"bun@1.3.0"}' > f/package.json; printf '{"engines":{"bun":"1.3.x"}}' > f/e.json
[ $1 = pm ] && cp f/package.json .; [ $1 = eng ] && cp f/e.json package.json; true; }''',
    factors={
        'ver': ['v1', 'v2', 'v2.0.1'], 'repo': ['none', 'pm', 'eng'],
        'bun-version': [ABS, '', '1.3.0', 'v1.3.0', ' 1.3.0 ', '1.3.x', '${{ null }}', Bad('nope'), Bad('9.9.9'), Bad('Latest')],
        'bun-version-file': [ABS, '', '.bun-version', '.tool-versions', 'f/package.json', 'f/e.json', Bad('missing')],
        'registry-url': [ABS, '', 'https://npm.pkg.github.com/', Bad('nope')], 'scope': [ABS, '', '@foo', 'Foo'], 'no-cache': [ABS, True, False, 'TRUE', Bad(''), Bad('yes')], 'token': TOKEN, 'typo': TYPO,
    })
SU['kb1'] = dict(tool='black', uses='psf/black', vercmd='cat bad.py', extra='(cat bad.py | md5sum; cat out.txt 2>/dev/null | sed -E "s/[0-9.]+(s|ms)//g; s/[0-9]{4}-[0-9-]+ [0-9:.+ ]+//g" | grep -v "^ *$" | sort | md5sum; ls out.txt 2>&1) | cut -c1-32 | tr "\\n" " "; echo', how='^(BLACK)', per=8,
    first="      - uses: actions/setup-python@v6\n        with: {python-version: '3.13'}\n",
    repo=r"""files() {
mkdir -p 'a b' sub; echo 'x = 1' > good.py; echo "y  =  'q'" > bad.py; echo "z  =  1" > 'a b/s p.py'; echo 'x = 1' > sub/ok.py; echo 'def (' > sub/broken.pyx
printf '{"cells":[{"cell_type":"code","execution_count":null,"metadata":{},"outputs":[],"source":["x  =  1"]}],"metadata":{"language_info":{"name":"python"}},"nbformat":4,"nbformat_minor":5}' > sub/n.ipynb
case $1 in req) printf '[tool.black]\nrequired-version = "25.1.0"\nskip-string-normalization = true\n' > pyproject.toml;; dep) printf '[project]\nname="a"\nversion="1"\n[project.optional-dependencies]\ndev = ["black[d]>=25.1,<26 ; python_version>\\"3\\""]\n' > pyproject.toml;; nodep) printf '[tool.black]\nline-length = 30\n' > pyproject.toml;; esac; true; }""",
    factors={
        'ver': ['stable', '26.10.0', '25.12.0', '25.1.0', '24.3.0', '23.12.1'], 'repo': ['none', 'req', 'dep', 'nodep'],
        'options': [ABS, '', '--check', '--check --quiet', '--check --verbose', '--check\n--diff', '-S  -l 60', '--check --include "\\.pyx?$"', Bad('--nope'), Bad("--check '")],
        'src': [ABS, '', '.', 'good.py', 'good.py bad.py', '"a b"', './sub', 'a\\ b/s\\ p.py', '-', Bad('missing.py'), Bad('*.py')],
        'jupyter': [ABS, True, False, 'TRUE', ''], 'version': [ABS, '', '25.1.0', '~= 25.1', '>=25.1,<25.10', '${{ 25.1 }}', Bad('nope'), Bad(' 25.1.0'), Bad('99.9')],
        'use_pyproject': [ABS, False, 'TRUE', '', Bad(True)], 'summary': [ABS, True, False, ''], 'black_args': [ABS, '', '--check good.py', ' ', Bad('--nope')],
        'output-file': [ABS, '', 'out.txt', '${{ github.workspace }}/out.txt', Bad('nodir/out.txt')], 'typo': TYPO,
    })
for _n, _k in SU.items():
    SETS[_n] = lambda n=_n, k=_k: gen_su(n, **k)




if __name__ == '__main__':
    for s in sys.argv[1:]:
        SETS[s]()
