"""MH, second array (more features, no blank in the working directory of a container job, mh1): covering array over workflow features: each pair of values of two features that can be combined occurs in at least one job.
   python3 findings/mh_gen2.py <fixture prefix> <seed> <files per fixture> [extra rows]     writes fixtures/<prefix>1..n and findings/mh_rows_<prefix>.json
One row of the array = one workflow file: `pre` (outputs), `main` (all features of the row), `post` and `fan` (consumers), directly or in a called
workflow. A value that has no effect in a row (`live`) does not count. Known issues are kept out: search KNOWN."""
import itertools, json, os, random, shutil, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = {
    # workflow
    'wname': 'none plain uni', 'runname': 'none ref event uni', 'wenv': 'none K Kexpr typed', 'wshell': 'none bash sh custom', 'wwd': 'none dot sub dots',
    'wperm': 'none contents empty readall', 'trig': 'push list filter dispatch', 'anchors': 'no yes', 'wconc': 'none group',
    # call
    'call': 'none one nested matrix', 'cin': 'literal expr default', 'csec': 'none inherit map', 'cout': 'plain coalesce json',
    # job
    'jname': 'none uni strat src', 'jneeds': 'one skipped failed', 'jif': 'none always expr notc', 'jcoe': 'none true expr leg', 'jtmo': 'none num expr',
    'mx': 'none static incexc fromjson one object', 'strat': 'default fffalse mpexpr ffexpr', 'cont': 'none alpine pyslim debian expr',
    'svc': 'none redis port emptyexpr', 'denv': 'none name url urlstep', 'jenv': 'none K Kexpr secret', 'jshell': 'none bash sh python', 'jwd': 'none sub expr',
    'jout': 'none multi masked json env', 'jperm': 'none contents empty', 'jconc': 'none group', 'runson': 'str list expr',
    # steps
    'cov': 'v4 v5 v6', 'coopt': 'none depth0 sparse ref nopersist', 'co2': 'none dirty noclean path', 'rshell': 'default bash sh python custom',
    'rwd': 'default rel expr made', 'renv': 'none K Kchain typed', 'rname': 'none expr uni multi', 'rif': 'none success envif false always',
    'rfail': 'ok coe coeexpr', 'rtmo': 'none num expr', 'rblock': 'lit fold single', 'genv': 'none simple heredoc overK emptyK', 'gpath': 'none dir space',
    'gout': 'simple heredoc json empty cmd', 'gsum': 'none yes', 'ann': 'none plain file matcher stop', 'mask': 'none value src multi',
    'hash': 'none env if nomatch multi', 'node': 'none main post postif', 'nwith': 'lit src typed', 'comp': 'none flat nested innercoe outercoe',
    'cwith': 'default src json hash', 'dact': 'none file image args', 'dstep': 'none args entry', 'bg': 'none wait par cancel coe uses',
    'upl': 'none one multi uni', 'dl': 'name pattern merge', 'cache': 'none miss hit restore', 'fail': 'none early late', 'obs': 'default always notc expr',
    'val': 'plain uni special multi lead', 'src': 'literal needs matrix inputs env', 'ctx': 'none matrix strategy inputs env needs', 'postif': 'none always result outputs',
    'fan': 'none fromout', 'setup': 'none node',
    # second array
    'failkind': 'exit comp docker node wd expr shell', 'gate': 'none stepsout contains starts nested', 'callif': 'none expr always', 'callperm': 'none contents',
    'noti': 'none failure success cancelled', 'eol': 'lf crlf bom', 'node2': 'none yes', 'wdact': 'none env needs',
}
F = {k: v.split() for k, v in F.items()}
NAMES = list(F)
BAD = []      # pairs that cannot be combined


def bad(a, avs, b, bvs):
    for x in avs.split():
        for y in bvs.split():
            assert x in F[a] and y in F[b], (a, x, b, y)
            BAD.append(((a, x), (b, y)))


bad('jneeds', 'skipped failed', 'jif', 'none expr')
bad('cont', 'alpine', 'wshell', 'bash custom')
bad('cont', 'alpine', 'jshell', 'bash python')
bad('cont', 'alpine', 'rshell', 'bash python custom')
bad('cont', 'debian', 'jshell', 'python')
bad('cont', 'debian', 'rshell', 'python')
bad('cont', 'alpine', 'node', 'main post postif')      # KNOWN pt3
bad('cont', 'alpine', 'comp', 'nested')                # KNOWN pt3
bad('cont', 'alpine', 'cache', 'miss hit restore')     # KNOWN pw2
bad('cont', 'alpine', 'setup', 'node')                 # KNOWN nt6
bad('cont', 'alpine', 'bg', 'uses')
bad('call', 'matrix', 'mx', 'static incexc fromjson one object')      # by design (ADR 0086): lci does not expand it
bad('src', 'matrix', 'mx', 'none')
bad('src', 'matrix', 'call', 'matrix')
bad('src', 'inputs', 'call', 'none')
bad('src', 'inputs', 'cin', 'default')
bad('fail', 'early', 'obs', 'default')
bad('failkind', 'node', 'cont', 'alpine')
bad('cont', 'alpine', 'node2', 'yes')
bad('rblock', 'fold', 'rshell', 'python')
BADSET = {}
for a, b in BAD:
    BADSET.setdefault(a, set()).add(b)
    BADSET.setdefault(b, set()).add(a)


def live(r, f):
    """has the value of f an effect in row r"""
    if f in ('cin', 'csec', 'cout'):
        return r['call'] != 'none'
    if f == 'strat':
        return r['mx'] != 'none'
    if f == 'nwith':
        return r['node'] != 'none'
    if f == 'cwith':
        return r['comp'] != 'none'
    if f == 'failkind':
        return r['fail'] != 'none'
    if f in ('callif', 'callperm'):
        return r['call'] != 'none'
    if f == 'dl':
        return r['upl'] != 'none'
    return True


NEED = {'cin': 'call', 'csec': 'call', 'cout': 'call', 'strat': 'mx', 'nwith': 'node', 'cwith': 'comp', 'dl': 'upl', 'failkind': 'fail', 'callif': 'call', 'callperm': 'call'}


def universe():
    U = set()
    for f, g in itertools.combinations(NAMES, 2):
        for v in F[f]:
            for w in F[g]:
                p = ((f, v), (g, w))
                if p[1] in BADSET.get(p[0], ()):
                    continue
                if NEED.get(f) == g and w == 'none' or NEED.get(g) == f and v == 'none':
                    continue
                # an activator that is refused: alpine with nwith and so on
                fs = [q for q in (f, g) if q in NEED]
                other = p[1] if f in NEED else p[0]
                if len(fs) == 1 and all((NEED[fs[0]], z) in BADSET.get(other, ()) for z in F[NEED[fs[0]]] if z != 'none'):
                    continue
                U.add(p)
    return U


def pairs(r):
    L = [(f, r[f]) for f in NAMES if live(r, f)]
    return set(itertools.combinations(L, 2))


def array(seed, cands=12, limit=400):
    rnd = random.Random(seed)
    U = universe()
    left = set(U)
    adj = {}
    for a, b in left:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)
    rows, idle = [], 0
    while left and len(rows) < limit and idle < 60:
        best, bn = None, -1
        S = sorted(left)
        for _ in range(cands):
            a, b = rnd.choice(S)
            r = {a[0]: a[1], b[0]: b[1]}
            for x in (a, b):
                if x[0] in NEED and NEED[x[0]] not in r:      # activate it
                    o = [v for v in F[NEED[x[0]]] if v != 'none' and not any((k, w) in BADSET.get((NEED[x[0]], v), ()) for k, w in r.items())]
                    if o:
                        r[NEED[x[0]]] = rnd.choice(o)
            order = [f for f in NAMES if f not in r]
            rnd.shuffle(order)
            ok = True
            for f in order:
                sc = []
                for v in F[f]:
                    if any((k, w) in BADSET.get((f, v), ()) for k, w in r.items()):
                        continue
                    ad = adj.get((f, v), ())
                    sc.append((sum((k, w) in ad for k, w in r.items()) + (0.5 if v != 'none' else 0), rnd.random(), v))
                if not sc:
                    ok = False
                    break
                r[f] = max(sc)[2]
            if not ok or r['wperm'] == 'empty' and r['jperm'] == 'contents' and r['call'] != 'none':      # GitHub refuses the file
                continue
            n = len(pairs(r) & left)
            if n > bn:
                best, bn = r, n
        if bn <= 0:
            idle += 1
            continue
        idle = 0
        rows.append({f: best[f] for f in NAMES})
        for a, b in pairs(best) & left:
            left.discard((a, b))
            adj[a].discard(b)
            adj[b].discard(a)
    return rows, U, left


# ------------------------------------------------------------------ yaml
class Fold(str):
    pass


class Single(str):
    pass


class Dumper(yaml.SafeDumper):
    anchors = False

    def ignore_aliases(self, d):
        return not self.anchors or not isinstance(d, (dict, list)) or not d


class ADumper(Dumper):
    anchors = True


for D in (Dumper, ADumper):
    D.add_representer(str, lambda d, v: d.represent_scalar('tag:yaml.org,2002:str', v, style='|' if '\n' in v and ' \n' not in v and v[0] != ' ' else None))
    D.add_representer(Fold, lambda d, v: d.represent_scalar('tag:yaml.org,2002:str', str(v), style='>'))
    D.add_representer(Single, lambda d, v: d.represent_scalar('tag:yaml.org,2002:str', str(v), style="'"))


def x(e):
    return '${{ ' + e + ' }}'


def lit(s):
    return "'" + s.replace("'", "''") + "'"


VAL = {'plain': 'plainval7', 'uni': 'ü 日本 é', 'special': 'a  b "q" \'z\' $HOME %25 \\n #c', 'multi': 'line1 x\nzwei ü\n\n  last9', 'lead': '  lead ::notice::x "" '}
P = 'p(){ printf \'DIFF::%s=%s\\n\' "$1" "$(printf %s "$2" | tr \'\\n\' \'|\')"; }\n'
PY = 'import os, sys\ndef p(k, v): print("DIFF::" + k + "=" + v.replace("\\n", "|"), flush=True)\ne = os.environ.get\n'
SUB = 'd/e f'


def build(r, n, rnd):
    """one row -> {file: yaml text}"""
    nn = f'{n:02d}'
    SUB = 'd/e f' if r['cont'] == 'none' else 'd/ef'      # KNOWN mh1
    X = 'x ü' if r['cont'] == 'none' else 'xü'
    val = VAL[r['val']]
    called = r['call'] != 'none'
    tag = 'inputs.tag' if called else "'t'"
    src = {'literal': lit(val) if '\n' not in val else "format('{0}', needs.pre.outputs.val)", 'needs': 'needs.pre.outputs.val', 'matrix': 'matrix.v', 'inputs': 'inputs.val', 'env': 'env.V'}[r['src']]
    jsrc = src if r['src'] != 'env' else 'needs.pre.outputs.val'      # no env context at job level
    dflt = r['jshell'] if r['jshell'] != 'none' else {'custom': 'bash --noprofile --norc -e {0}'}.get(r['wshell'], r['wshell'])
    if dflt == 'none':
        dflt = 'default'
    obs = {'default': None, 'always': 'always()', 'notc': x('!cancelled()'), 'expr': 'success() || failure()'}[r['obs']]
    leg = x('strategy.job-index') + '-' + x(tag)

    def st(name, run, id=None, o=True, **kw):
        s = {}
        if name:
            s['name'] = name
        if id:
            s['id'] = id
        if o and obs and 'if' not in kw:
            s['if'] = obs
        s.update(kw)
        s['run'] = P + run
        if dflt == 'python' and 'shell' not in s:
            s['shell'] = 'sh'
        return s

    def us(name, uses, with_=None, id=None, o=True, **kw):
        s = {}
        if name:
            s['name'] = name
        if id:
            s['id'] = id
        if o and obs and 'if' not in kw:
            s['if'] = obs
        s['uses'] = uses
        s.update(kw)
        if with_:
            s['with'] = with_
        return s

    def probe(k):
        env = {'PV': x(src), 'PK': x('env.K'), 'PS': x('job.status'), 'PO': x('steps.r.outcome') + '/' + x('steps.r.conclusion') + '/' + x('steps.boom.conclusion'), 'PI': x('inputs.q') + '/' + x('github.event_name')}
        if dflt == 'python':
            t = PY + (f'w = os.environ["GITHUB_WORKSPACE"]\np("{k}.cwd", os.getcwd().replace(w, "W"))\np("{k}.K", e("K", "unset") + " " + e("PK", ""))\np("{k}.T", e("T", "unset") + "/" + e("N", "unset"))\np("{k}.v", e("PV", ""))\n'
                      f'p("{k}.st", e("PS", "") + " " + e("PO", "") + " " + e("PI", ""))\np("{k}.env", " ".join(sorted(q for q in os.environ if q.startswith("MH_"))))\n')
        else:
            t = P + (f'p {k}.cwd "$(pwd | sed "s#^$GITHUB_WORKSPACE#W#")"\np {k}.K "${{K-unset}} $PK"\np {k}.T "${{T-unset}}/${{N-unset}}"\np {k}.v "$PV"\n'
                     f'p {k}.st "$PS $PO $PI"\np {k}.env "$(env | grep -o "^MH_[A-Z0-9_]*" | LC_ALL=C sort | tr "\\n" " ")"\np {k}.opt "$-"\n')
            if not (dflt == 'sh' or dflt == 'default' and r['cont'] != 'none'):
                t += f'p {k}.pipefail "$(set -o | grep pipefail | tr -d "[:blank:]")"\n'
        return {'name': f'probe {k}', 'if': 'always()', 'env': env, 'run': t}

    B = []      # blocks
    # ---- run step
    lang = {'default': None, 'bash': 'bash', 'sh': 'sh', 'python': 'python', 'custom': 'bash -e {0} x1 "y z"'}[r['rshell']]
    eff = lang or dflt
    s = {'id': 'r'}
    nm = {'none': None, 'expr': 'run ' + x('env.K') + ' ' + x('github.ref_type'), 'uni': 'Prüfung 日本 🎉', 'multi': 'first\nsecond ' + x('job.status')}[r['rname']]
    if nm:
        s = {'name': nm, 'id': 'r'}
    q = {'none': obs, 'success': 'success()', 'envif': f"env.K != 'no' && {src} != ''", 'false': x('false'), 'always': x('always()')}[r['rif']]
    if q:
        s['if'] = q
    if lang:
        s['shell'] = lang
    pre = []
    wd = {'default': None, 'rel': SUB, 'expr': x("env.NOPE || 'd'"), 'made': f'made-{nn}/{X}'}[r['rwd']]
    if wd:
        s['working-directory'] = wd
    if r['rwd'] == 'made':
        pre.append(st('make dir', f'mkdir -p "$GITHUB_WORKSPACE/made-{nn}/{X}"\n'))
    ev = {'none': None, 'K': {'K': 'fromstep'}, 'Kchain': {'K': 'c-' + x('env.K'), 'K2': x('env.K') + '+' + x(src)}, 'typed': {'T': 1.50, 'N': None, 'K': True}}[r['renv']]
    if ev:
        s['env'] = ev
    if r['rtmo'] != 'none':
        s['timeout-minutes'] = 4 if r['rtmo'] == 'num' else x("fromJSON('[2,3]')[1]")
    if r['rfail'] != 'ok':
        s['continue-on-error'] = True if r['rfail'] == 'coe' else x("env.K != 'zz' && github.event_name == 'push'")
    code = 0 if r['rfail'] == 'ok' else 3
    if eff == 'python':
        t = PY + 'p("r.cwd", os.getcwd().replace(os.environ["GITHUB_WORKSPACE"], "W"))\np("r.K", e("K", "unset") + " " + e("K2", "unset") + " " + e("T", "unset") + "/" + e("N", "unset"))\n'
        t += 'o = open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8")\n' + {
            'simple': 'o.write("o=a=b c\\n")\n', 'heredoc': 'o.write("o<<EOF_X\\nz1 ü\\nEOF\\n\\nz3\\nEOF_X\\n")\n', 'json': 'o.write(\'o={"a": [1, "ü"], "b": null}\\n\')\n', 'empty': 'o.write("o=\\n")\n', 'cmd': 'print("::set-output name=o::py%0Acmd %25", flush=True)\n'}[r['gout']]
        t += f'o.close()\nsys.exit({code})\n'
        if r['rblock'] == 'single':
            t = Single(t)
    elif r['rblock'] == 'fold':
        w = {'simple': 'echo "o=a=b c"', 'heredoc': "printf 'o<<EOF_X\\nz1 ü\\nEOF\\n\\nz3\\nEOF_X\\n'", 'json': "echo 'o={\"a\": [1, \"ü\"], \"b\": null}'", 'empty': 'echo "o="', 'cmd': 'echo "o=x%0Ay"'}[r['gout']]
        t = Fold(f'echo "DIFF::r.K=${{K-unset}} ${{K2-unset}} ${{T-unset}}/${{N-unset}}" && {w} >> "$GITHUB_OUTPUT" && echo "DIFF::r.args=$# ${{1-}} ${{2-}}" && exit {code}\n')
    else:
        w = {'simple': 'echo "o=a=b c"', 'heredoc': "printf 'o<<EOF_X\\nz1 ü\\nEOF\\n\\nz3\\nEOF_X\\n'", 'json': "echo 'o={\"a\": [1, \"ü\"], \"b\": null}'", 'empty': 'echo "o="', 'cmd': 'echo "o=x%0Ay"'}[r['gout']]
        t = P + f'p r.cwd "$(pwd | sed "s#^$GITHUB_WORKSPACE#W#")"\np r.K "${{K-unset}} ${{K2-unset}} ${{T-unset}}/${{N-unset}}"\np r.args "$# ${{1-}} ${{2-}} $-"\n{w} >> "$GITHUB_OUTPUT"\nexit {code}\n'
        if r['gout'] == 'cmd':
            t = t.replace('echo "o=x%0Ay" >> "$GITHUB_OUTPUT"', 'echo "::set-output name=o::sh%0Acmd %25"')
        if r['rblock'] == 'single':
            t = Single(t)
    s['run'] = t
    B.append(pre + [s, st('after r', 'p r.o "$O"\n', env={'O': x('steps.r.outputs.o') + ' ' + x('steps.r.outcome') + '/' + x('steps.r.conclusion')})])
    # ---- file commands
    if r['genv'] != 'none':
        w = {'simple': 'echo "MH_E1=v1" >> "$GITHUB_ENV"\n', 'heredoc': '{ echo "MH_E1<<__D"; printf "%s\\n" "$SV"; echo "__D"; } >> "$GITHUB_ENV"\n', 'emptyK': 'echo "K=" >> "$GITHUB_ENV"\necho "MH_E1=" >> "$GITHUB_ENV"\n', 'overK': 'echo "K=fromgenv" >> "$GITHUB_ENV"\necho "MH_E1=k" >> "$GITHUB_ENV"\n'}[r['genv']]
        B.append([st('set env', w + 'p genv.same "${MH_E1-unset}"\n', env={'SV': x(src)}), st('see env', 'p genv.e "$MH_E1 $A"\np genv.K "${K-unset} $B"\n', env={'A': x('env.MH_E1'), 'B': x('env.K')})])
    if r['gpath'] != 'none':
        d = 'bin' if r['gpath'] == 'dir' else 'b ü n'
        B.append([st('set path', f'mkdir -p "$RUNNER_TEMP/{d}"\nprintf \'#!/bin/sh\\necho tool-{nn}\\n\' > "$RUNNER_TEMP/{d}/mhtool"\nchmod +x "$RUNNER_TEMP/{d}/mhtool"\necho "$RUNNER_TEMP/{d}" >> "$GITHUB_PATH"\n'), st('see path', 'p gpath.t "$(mhtool)"\n')])
    if r['gsum'] == 'yes':
        B.append([st('summary', 'echo "# t $SV" >> "$GITHUB_STEP_SUMMARY"\np gsum.n "$(wc -c < "$GITHUB_STEP_SUMMARY" | tr -d " ")"\n', env={'SV': x(src)}), st(None, 'p gsum.next "$(wc -c < "$GITHUB_STEP_SUMMARY" | tr -d " ")"\n')])
    # ---- commands
    if r['ann'] != 'none':
        w = {'plain': 'echo "::notice::n $SV1"\necho "::warning title=T ü::w"\necho "::error::e"\n', 'file': f'echo "::warning file=d/a.txt,line=1,endLine=1,col=2,endColumn=3,title=tt::m{nn} $SV1"\necho "::error file=nope.txt,line=9::gone"\n',
             'matcher': 'echo "::add-matcher::.github/m.json"\necho "d/a.txt:1:2: error: bad thing $SV1"\necho "d/a.txt:2: warning: meh"\necho "::remove-matcher owner=mh::"\necho "d/a.txt:1:2: error: not seen"\n',
             'stop': 'echo "::stop-commands::tok9x"\necho "::error::hidden"\necho "::tok9x::"\necho "::notice::shown $SV1"\necho "::debug::dbg"\n'}[r['ann']]
        B.append([st('annotate', 'SV1=$(printf %s "$SV" | head -n 1)\n' + w + 'p ann.done 1\n', id='ann', env={'SV': x(src)})])
    if r['mask'] != 'none':
        w = {'value': 'echo "::add-mask::sekret-55"\np mask.a "x sekret-55 y"\n', 'src': 'M=$(printf %s "$SV" | sed "s/%/%25/g" | tr "\\n" "\\001" | sed "s/\\x01/%0A/g")\necho "::add-mask::$M"\np mask.a "x $SV y"\n',
             'multi': 'echo "::add-mask::mline-one%0Amline-two"\np mask.a "x mline-two mline-one y"\n'}[r['mask']]
        B.append([st('mask', w, env={'SV': x(src)}), st(None, 'p mask.b "sekret-55 mline-one ${#SV} $SV"\n', env={'SV': x(src)})])
    if r['hash'] != 'none':
        h = {'env': "hashFiles('d/**')", 'if': "hashFiles('d/a.txt')", 'nomatch': "hashFiles('zz/**')", 'multi': "hashFiles('d/**', '!d/e*/**')"}[r['hash']]
        kw = {'env': {'H': x(h), 'H2': x("format('{0}{1}', " + h + ", '-')")}}
        if r['hash'] == 'if':
            kw['if'] = f"{obs.replace('${{', '').replace('}}', '').strip() if obs else 'success()'} && {h} != ''" if r['obs'] != 'expr' else f"({obs}) && {h} != ''"
            if r['obs'] == 'notc':
                kw['if'] = x(kw['if'])
        B.append([st('hash', 'p hash.v "$H $H2"\n', **kw)])
    # ---- actions
    if r['node'] != 'none':
        a = {'main': 'mhmain', 'post': 'mhpost', 'postif': 'mhpostif'}[r['node']]
        w = {'lit': {'a': 'x y', 'B-c': ''}, 'src': {'a': x(src), 'B-c': x('env.K')}, 'typed': {'a': 1.50, 'B-c': True}}[r['nwith']]
        B.append([us(None, './.github/actions/' + a, w, id='node'), st('after node', 'p node.o "$O"\np node.env "${MH_NODE-unset}"\n', env={'O': x('steps.node.outputs.v') + ' ' + x('steps.node.outcome')})])
    if r['comp'] != 'none':
        a = {'nested': 'mhnest'}.get(r['comp'], 'mhcomp')
        w = {'default': {}, 'src': {'a': x(src)}, 'json': {'a': x("toJSON(fromJSON('{\"k\": [1, true, null]}'))")}, 'hash': {'a': x("hashFiles('d/a.txt')")}}[r['cwith']]
        if r['comp'] in ('innercoe', 'outercoe'):
            w['mode'] = r['comp']
        s = us('comp ' + r['comp'], './.github/actions/' + a, w, id='comp', env={'CE': 'ce-' + x('env.K')})
        if r['comp'] == 'outercoe':
            s['continue-on-error'] = True
        B.append([s, st('after comp', 'p comp.o "$O"\np comp.env "${MH_COMP-unset} ${CE-unset}"\n', env={'O': x('steps.comp.outputs.o') + ' ' + x('steps.comp.outputs.w') + ' ' + x('steps.comp.outcome') + '/' + x('steps.comp.conclusion')})])
    if r['dact'] != 'none':
        a = {'file': 'mhdock', 'image': 'mhimg', 'args': 'mhargs'}[r['dact']]
        B.append([us('dact', './.github/actions/' + a, {'a': x(src)}, id='dact', env={'DE': x('env.K')}), st('after dact', 'p dact.o "$O"\np dact.env "${MH_DOCK-unset}"\n', env={'O': x('steps.dact.outputs.v') + ' ' + x('steps.dact.outcome')})])
    if r['dstep'] != 'none':
        w = {'args': {'args': 'echo "DIFF::dstep.a=one two"'}, 'entry': {'entrypoint': '/bin/sh', 'args': '-c "echo DIFF::dstep.k=$K; echo DIFF::dstep.wd=$(pwd)"'}}[r['dstep']]
        B.append([us('dstep', 'docker://alpine:3.20', w, env={'K': x('env.K')})])
    if r['bg'] != 'none':
        b = r['bg']
        run = 'sleep 0.4\n{ echo "v<<__D"; printf "bg %s\\n" "$SV2"; echo "__D"; } >> "$GITHUB_OUTPUT"\necho "MH_BG=1" >> "$GITHUB_ENV"\np bg.in "${K-unset}"\n'
        ge = {'SV2': x('env.K')}
        rd = st('after bg', 'p bg.o "$O"\np bg.env "${MH_BG-unset}"\n', env={'O': x('steps.bg1a.outputs.v') + ' ' + x("steps.bg1a.outcome || 'skipped'") + '/' + x("steps.bg1a.conclusion || 'skipped'")})
        if b == 'wait':
            B.append([st(None, run, id='bg1a', background=True, env=ge), st('fg', 'p bg.fg "${MH_BG-unset}"\n'), {'wait': 'bg1a', 'name': 'join 1'}, rd])
        elif b == 'par':
            B.append([{'parallel': [st(None, run, id='bg1a', env=ge), st(None, 'p bg.b "$K"\necho "v=2" >> "$GITHUB_OUTPUT"\n', id='bg1b')]}, rd])
        elif b == 'cancel':
            f = '"$RUNNER_TEMP/bgup"'
            B.append([st(None, f'echo "v=up" >> "$GITHUB_OUTPUT"\ntrap "exit 0" INT TERM\n: > {f}\nfor i in $(seq 200); do sleep 0.2; done\n', id='bg1a', background=True),
                      st('fg', f'for i in $(seq 100); do [ -f {f} ] && break; sleep 0.1; done\np bg.fg up\n'), {'cancel': 'bg1a', 'name': 'stop 1'}, rd])
        elif b == 'coe':
            B.append([st(None, run + 'exit 4\n', id='bg1a', background=True, env=ge, **{'continue-on-error': True}), {'wait-all': True}, rd])
        else:
            B.append([us(None, './.github/actions/mhmain', {'a': x(src)}, id='bg1a', background=True), {'wait': ['bg1a'], 'name': 'join 1'}, rd])
    if r['ctx'] != 'none':
        B.append([st('ctx', 'p ctx.' + r['ctx'] + ' "$C"\n', env={'C': x('toJSON(' + r['ctx'] + ')')})])
    if r['svc'] != 'none':
        B.append([st('svc', 'p svc.s "$C"\n', env={'C': ' '.join(x(e) for e in ("job.services.r.id != ''", "job.services.r.ports['6379'] != ''", "job.services.r.network != ''", "job.container.id != ''"))})])
    if r['setup'] == 'node':
        B.append([us('setup', 'actions/setup-node@v5', {'node-version': 22, 'package-manager-cache': False}, id='setup'), st('after setup', 'p setup.v "$(node -p "process.version.split(\'.\')[0]") $O"\n', env={'O': x("startsWith(steps.setup.outputs.node-version, 'v22.')")})])
    # ---- artifacts and cache
    an = f'mh-{nn}-' + ('ü ' if r['upl'] == 'uni' else '') + leg
    if r['upl'] != 'none':
        d = f'up{nn}'
        w = {'one': x('runner.temp') + f'/{d}', 'multi': x('runner.temp') + f'/{d}/**/*.txt\n' + x('runner.temp') + f'/{d}/sub\n!' + x('runner.temp') + f'/{d}/x.txt\n', 'uni': x('runner.temp') + f'/{d}/sub'}[r['upl']]
        B.append([st('files', f'mkdir -p "$RUNNER_TEMP/{d}/sub/ü d"\ncd "$RUNNER_TEMP/{d}"\nprintf "%s" "$SV" > a.txt\necho x > x.txt\necho "$L" > "leg-$L.txt"\n: > "sub/ü d/empty"\necho s > sub/s.log\n', env={'SV': x(src), 'L': leg}),
                  us('upload', 'actions/upload-artifact@v' + str(4 + n % 3), {'name': an, 'path': w}, id='upl'), st('after upload', 'p upl.o "$O"\n', env={'O': x("steps.upl.outputs.artifact-id != ''") + ' ' + x('steps.upl.outcome')})])
    if r['cache'] != 'none':
        k = f'mh-{nn}-' + x('github.run_id') + '-' + leg + '-' + x('hashFiles(\'d/a.txt\')')
        p = x('runner.temp') + f'/ca{nn}'
        sh = f'$RUNNER_TEMP/ca{nn}'
        mk = st('cache files', f'mkdir -p "{sh}/ü"\necho 1 > "{sh}/a"\necho 2 > "{sh}/ü/b c"\n')
        if r['cache'] == 'miss':
            c = [us('cache', 'actions/cache@v5', {'path': p, 'key': k}, id='cache'), mk]
        else:
            c = [mk, us('save', 'actions/cache/save@v5', {'path': p, 'key': k}), st('rm', f'rm -rf "{sh}"\n'),
                 us('cache', 'actions/cache/restore@v5' if n % 2 else 'actions/cache@v5', {'path': p, 'key': k if r['cache'] == 'hit' else k + '-new', **({'restore-keys': f'nope-\nmh-{nn}-' + x('github.run_id') + '-' + leg + '-\n'} if r['cache'] == 'restore' else {})}, id='cache')]
        B.append(c + [st('after cache', f'p cache.o "$O $(cd "{sh}" && find . -type f | LC_ALL=C sort | tr "\\n" " ")"\n', env={'O': '[' + x('steps.cache.outputs.cache-hit') + '] ' + x("startsWith(steps.cache.outputs.cache-matched-key, 'mh-')") + ' ' + x('steps.cache.outcome')})])
    rnd.shuffle(B)
    # ---- failing step
    if r['fail'] != 'none':
        fk = {'exit': {'run': 'exit(7)\n' if dflt == 'python' else 'exit 7\n'}, 'comp': {'uses': './.github/actions/mhcomp', 'with': {'mode': 'boom'}}, 'docker': {'uses': 'docker://alpine:3.20', 'with': {'args': 'sh -c "echo out; exit 9"'}},
              'node': {'uses': './.github/actions/mhfail'}, 'wd': {'run': 'echo "DIFF::fail.wd=ran"\n', 'shell': 'sh', 'working-directory': 'nope/x'}, 'expr': {'env': {'E': x("fromJSON('{bad')")}, 'run': 'echo "DIFF::fail.expr=ran"\n', 'shell': 'sh'},
              'shell': {'run': 'echo x\n', 'shell': 'nosuchshell {0}'}}[r['failkind']]
        b = [{'name': 'boom', 'id': 'boom', **fk}, {'name': 'default if', 'run': 'exit(8)\n' if dflt == 'python' else 'echo "DIFF::fail.default=ran"\n'},
             st('on failure', 'p fail.on "$PS"\n', o=False, **{'if': 'failure()', 'env': {'PS': x('job.status')}}), st('on success', 'p fail.succ ran\n', o=False, **{'if': "success() && env.K != 'zz'"}),
             st('steps ctx', 'p fail.boom "$PS"\n', o=False, **{'if': "always() && steps.boom.outcome == 'failure'", 'env': {'PS': x('steps.boom.outputs.x') + x('steps.boom.conclusion')}})]
        B.insert(0 if r['fail'] == 'early' else max(1, len(B) - 2), b)
    if r['gate'] != 'none':
        g = {'stepsout': "steps.r.outputs.o != '' && steps.r.outcome == 'success'", 'contains': "always() && contains(steps.*.outcome, 'failure')", 'starts': "!cancelled() && startsWith(github.ref, 'refs/heads/FX')", 'nested': f"(success() && env.K != 'fromjob') || (failure() && {src} != '')"}[r['gate']]
        B.append([st('gate', 'p gate.g "$G"\n', o=False, env={'G': x('steps.r.outcome') + ' ' + x('job.status')}, **{'if': x(g)})])
    if r['node2'] == 'yes':
        B.insert(len(B) // 2, [us('second', './.github/actions/mhpost', {'a': 'second ' + x('env.K')}, id='node2')])
    if r['wdact'] != 'none':      # composite with a value that comes from env or needs, called with a relative path that is not clean
        B.append([us('wdact', './.github//actions/../actions/mhcomp', {'a': {'env': x("env.K || 'noK'"), 'needs': x("join(needs.*.result, '+')")}[r['wdact']]}, id='wda'), st('after wdact', 'p wdact.o "$O"\n', env={'O': x('steps.wda.outputs.o')})])
    # ---- second checkout
    if r['co2'] != 'none':
        w = {'dirty': {}, 'noclean': {'clean': False}, 'path': {'path': f'other-{nn}'}}[r['co2']]
        see = f'cd "$GITHUB_WORKSPACE"\np co2.s "$(cat co/t.txt) $(ls new-{nn}.txt 2>/dev/null || echo none) $(ls other-{nn}/d 2>/dev/null | tr "\\n" " ")"\n'
        B.append([st('dirty', f'cd "$GITHUB_WORKSPACE"\necho changed > co/t.txt\necho n > new-{nn}.txt\n'), us('checkout 2', 'actions/checkout@' + r['cov'], w), st('see co2', see, **{'if': 'always()'}),
                  st('undo', f'cd "$GITHUB_WORKSPACE"\nprintf "orig\\n" > co/t.txt\nrm -rf new-{nn}.txt other-{nn}\n', **{'if': 'always()'})])
    # ---- output step
    w = 'echo "o1=plain out" >> "$GITHUB_OUTPUT"\necho \'list=["a", "b ü"]\' >> "$GITHUB_OUTPUT"\necho "u=https://example.com/$GITHUB_SHA" >> "$GITHUB_OUTPUT"\n'
    outs = {'o1': x('steps.out.outputs.o1'), 'list': x('steps.out.outputs.list'), 'res': x('job.status') + ' ' + x('steps.r.outcome')}
    if r['jout'] == 'multi':
        w += '{ echo "o2<<__D"; printf "%s\\n" "$SV"; echo "__D"; } >> "$GITHUB_OUTPUT"\n'
    elif r['jout'] == 'masked':
        w += 'echo "::add-mask::hide-77"\necho "o2=a hide-77 b" >> "$GITHUB_OUTPUT"\n'
    elif r['jout'] == 'json':
        w += 'echo \'o2={"x": {"y": [1, 2.50, "ü"]}}\' >> "$GITHUB_OUTPUT"\n'
    if r['jout'] == 'env':
        outs['o2'] = x('env.K') + '-' + x('env.MH_E1') + '-' + x('env.MH_COMP')
    elif r['jout'] != 'none':
        outs['o2'] = x('steps.out.outputs.o2')
    first = {'name': 'checkout', 'uses': 'actions/checkout@' + r['cov']}
    w1 = {'none': None, 'depth0': {'fetch-depth': 0}, 'sparse': {'sparse-checkout': '.github\nd\nco\n', 'sparse-checkout-cone-mode': True}, 'ref': {'ref': x('github.sha')}, 'nopersist': {'persist-credentials': False}}[r['coopt']]
    if w1:
        first['with'] = w1
    mid = max(1, len(B) // 2)
    steps = [first, st('git', 'cd "$GITHUB_WORKSPACE"\np co.ls "$(ls -d d co src 2>/dev/null | tr "\\n" " ")"\n' + ('p co.n "$(git rev-list --count HEAD | sed "s/^1$/one/;s/^[0-9][0-9]*$/many/")"\n' if r['cont'] == 'none' else ''), o=False), probe('p1')]
    for b in B[:mid]:
        steps += b
    steps.append(probe('p2'))
    for b in B[mid:]:
        steps += b
    steps += [st('out', w, id='out', env={'SV': x(src)}, **{'if': 'always()'}), probe('p3'),
              st('steps', 'p s.ctx "$SJ"\n', env={'SJ': x('toJSON(steps)')}, **{'if': 'always()'}), st('final', 'p s.f "$C"\n', env={'C': x("contains(steps.*.outcome, 'failure')") + x("contains(steps.*.conclusion, 'failure')") + x("contains(steps.*.outcome, 'skipped')")}, **{'if': 'always()'})]

    # ------------------------------------------------ jobs
    J = {}
    dot = {'run': {'working-directory': '.'}} if r['wwd'] in ('sub', 'dots') else None

    def job(j):
        if dot:
            j['defaults'] = dot
        return j
    w = P + ('' if r['wshell'] != 'python' else '')
    J['pre'] = job({'runs-on': 'ubuntu-latest', 'outputs': {'val': x('steps.o.outputs.val'), 'mx': x('steps.o.outputs.mx'), 'img': x('steps.o.outputs.img')}, 'steps': [
        {'id': 'o', 'env': {'V': val, 'MX': json.dumps({'i': [1, 2], 'v': [val]}, ensure_ascii=False)}, 'run': '{ echo "val<<__D"; printf "%s\\n" "$V"; echo "__D"; printf "mx=%s\\n" "$MX"; echo "img=python:3.12-slim"; } >> "$GITHUB_OUTPUT"\n'}]})
    needs = ['pre']
    if r['jneeds'] == 'skipped':
        J['skip'] = {'runs-on': 'ubuntu-latest', 'if': x("github.event_name == 'nope'"), 'steps': [{'run': 'exit 1\n'}]}
        needs.append('skip')
    if r['jneeds'] == 'failed':
        J['bad'] = job({'runs-on': 'ubuntu-latest', 'outputs': {'z': x('steps.z.outputs.z')}, 'steps': [{'id': 'z', 'run': 'echo "z=zz" >> "$GITHUB_OUTPUT"\nexit 5\n'}]})
        needs.append('bad')
    m = {}
    nm = {'none': None, 'uni': 'Haupt ü 🎉 job' + (' ' + x('strategy.job-index') if r['mx'] != 'none' else ''), 'strat': 'main ' + x('strategy.job-index') + '/' + x('strategy.job-total') + ' ' + x("matrix.i || 'nomx'"), 'src': 'main [' + x(jsrc) + ']' + (' ' + x('strategy.job-index') if r['mx'] != 'none' else '')}[r['jname']]
    if nm:
        m['name'] = nm
    m['needs'] = needs if len(needs) > 1 or n % 2 else 'pre'
    q = {'none': None, 'always': 'always()', 'expr': "github.event_name == 'push' && needs.pre.outputs.val != ''", 'notc': x("!cancelled() && needs.pre.result == 'success'")}[r['jif']]
    if q:
        m['if'] = q
    m['runs-on'] = {'str': 'ubuntu-latest', 'list': ['ubuntu-latest'], 'expr': x("github.event_name == 'push' && 'ubuntu-latest' || 'nope'")}[r['runson']]
    if r['mx'] != 'none':
        L = x('needs.pre.outputs.val')
        mx = {'static': {'i': [1, 2], 'v': [L]}, 'incexc': {'i': [1, 2, 3], 'v': [L], 'exclude': [{'i': 2}], 'include': [{'i': 1, 'extra': 'e1'}, {'i': 9, 'v': L}]}, 'fromjson': x('fromJSON(needs.pre.outputs.mx)'),
              'one': {'v': [L]}, 'object': {'i': [{'n': 'x', 'l': [1, 2]}, {'n': 'ü', 'z': None}], 'v': [L]}}[r['mx']]
        m['strategy'] = {'matrix': mx}
        if r['strat'] == 'fffalse':
            m['strategy']['fail-fast'] = False
        elif r['strat'] == 'mpexpr':
            m['strategy'].update({'max-parallel': x('fromJSON(\'2\')'), 'fail-fast': False})
        elif r['strat'] == 'ffexpr':
            m['strategy']['fail-fast'] = x("github.event_name != 'push'")
        if r['fail'] != 'none' and r['strat'] == 'default':
            m['strategy']['fail-fast'] = False      # the cancel moment is a race
    if r['cont'] != 'none':
        img = {'alpine': 'alpine:3.20', 'pyslim': 'python:3.12-slim', 'debian': 'debian:12-slim', 'expr': None}[r['cont']]
        m['container'] = img if img and r['cont'] != 'pyslim' else {'image': img or x('needs.pre.outputs.img'), 'env': {'CENV': 'c1', 'K': 'fromcontainer'}, 'options': '--cpus 1'}
    if r['svc'] != 'none':
        m['services'] = {'r': {'image': x("github.event_name == 'nope' && 'redis:7-alpine' || ''") if r['svc'] == 'emptyexpr' else 'redis:7-alpine', **({'ports': ['6379']} if r['svc'] == 'port' else {})}}
    if r['denv'] != 'none':
        m['environment'] = {'name': 'nu-env', 'url': {'name': {'name': 'nu-env'}, 'url': {'name': 'nu-env', 'url': 'https://example.com/' + x('github.sha')}, 'urlstep': {'name': 'nu-env', 'url': x('steps.out.outputs.u')}}[r['denv']].get('url')}
        if r['denv'] == 'name':
            m['environment'] = 'nu-env'
    if r['jcoe'] != 'none':
        m['continue-on-error'] = True if r['jcoe'] == 'true' else x('strategy.job-index == 0') if r['jcoe'] == 'leg' else x("needs.pre.result == 'success'")
    m['timeout-minutes'] = {'none': 6, 'num': 5, 'expr': x("fromJSON('6')")}[r['jtmo']]
    env = {'none': {}, 'K': {'K': 'fromjob'}, 'Kexpr': {'K': 'j-' + x(jsrc)}, 'secret': {'K': 'fromjob', 'MH_S': x('secrets.TOK')}}[r['jenv']]
    if r['src'] == 'env':
        env['V'] = x('needs.pre.outputs.val')
    if env:
        m['env'] = env
    run = {}
    if r['jshell'] != 'none':
        run['shell'] = r['jshell']
    if r['jwd'] != 'none':
        run['working-directory'] = 'd' if r['jwd'] == 'sub' else x("needs.pre.result == 'success' && '" + SUB + "' || 'nope'")
    if run:
        m['defaults'] = {'run': run}
    if r['jperm'] != 'none':
        m['permissions'] = {'contents': 'read'} if r['jperm'] == 'contents' else {}
    if r['jconc'] == 'group':
        m['concurrency'] = {'group': f'mh-{nn}-' + x('github.run_id') + '-' + leg, 'cancel-in-progress': x("github.ref_name == 'nope'")}
    m['outputs'] = outs
    m['steps'] = steps
    J['main'] = m

    def consumers(need, o1, base):
        """post and fan: run in the caller when there is a call"""
        j = job({'needs': [need, 'top'] if called else need, 'runs-on': 'ubuntu-latest'})
        q = {'none': None, 'always': 'always()', 'result': f"needs.{need}.result == 'success' || failure()", 'outputs': f"always() && needs.{need}.outputs.o1 != ''"}[r['postif']]
        if q:
            j['if'] = q
        sts = [{'name': 'needs', 'env': {'N': x(f'toJSON(needs.{need})'), 'O2': x(f'needs.{need}.outputs.o2'), 'R': x(f'needs.{need}.result') + ' ' + x("contains(needs.*.result, 'failure')")}, 'run': P + 'p post.n "$N"\np post.o2 "$O2"\np post.r "$R"\n'}]
        if r['upl'] != 'none':
            nm0 = f'mh-{nn}-' + ('ü ' if r['upl'] == 'uni' else '')
            w = {'name': {'name': nm0 + '0-' + ('t' if r['call'] != 'matrix' else 'm1')}, 'pattern': {'pattern': f'mh-{nn}-*'}, 'merge': {'pattern': f'mh-{nn}-*', 'merge-multiple': True}}[r['dl']]
            sts += [{'name': 'download', 'id': 'dl', 'if': 'always()', 'continue-on-error': True, 'uses': 'actions/download-artifact@v' + str(5 + n % 3), 'with': dict(w, path=x('runner.temp') + '/dl')},
                    {'name': 'list', 'if': 'always()', 'env': {'O': x('steps.dl.outcome')}, 'run': P + 'cd "$RUNNER_TEMP"\np dl.o "$O"\np dl.l "$(find dl -type f | LC_ALL=C sort | while read -r f; do printf "%s:%s " "$f" "$(cksum < "$f" | cut -d" " -f1)"; done)"\n'}]
        j['steps'] = sts
        out = {'post': j}
        if r['noti'] != 'none':
            out['noti'] = job({'needs': [need, 'post'] if n % 2 else need, 'if': {'failure': 'failure()', 'success': 'success()', 'cancelled': x('!cancelled() && !failure()')}[r['noti']], 'runs-on': 'ubuntu-latest', 'steps': [{'env': {'R': x("join(needs.*.result, ',')")}, 'run': P + 'p noti.r "$R"\n'}]})
        if r['fan'] == 'fromout':
            out['fan'] = job({'needs': need, 'if': f"always() && needs.{need}.outputs.list != ''", 'strategy': {'matrix': {'q': x(f'fromJSON(needs.{need}.outputs.list)')}, 'max-parallel': 1}, 'runs-on': 'ubuntu-latest', 'steps': [{'env': {'Q': x('matrix.q') + ' ' + x('strategy.job-total')}, 'run': P + 'p fan.q "$Q"\n'}]})
        return out

    # ------------------------------------------------ files
    head = {}
    if r['wname'] != 'none':
        head['name'] = {'plain': f'mh {nn}', 'uni': f'Ablauf ü: {nn} #x'}[r['wname']]
    top = dict(head)
    if r['runname'] != 'none':
        top['run-name'] = {'ref': f'{nn} on ' + x('github.ref_name'), 'event': f'{nn} ' + x("vars.NOPE || github.event_name"), 'uni': f'{nn} ü 🎉 ' + x("format('{0}:{1}', github.run_attempt, inputs.q)")}[r['runname']]
    top['on'] = {'push': 'push', 'list': ['push', 'pull_request'], 'filter': {'push': {'branches': ['fx/**', '!main']}}, 'dispatch': {'push': None, 'workflow_dispatch': {'inputs': {'q': {'type': 'string', 'default': 'dq'}}}}}[r['trig']]
    mid = {}
    if r['wperm'] != 'none':
        top['permissions'] = {'contents': {'contents': 'read'}, 'empty': {}, 'readall': 'read-all'}[r['wperm']]
    if r['wconc'] == 'group':
        top['concurrency'] = {'group': f'mh-w{nn}-' + x('github.run_id'), 'cancel-in-progress': True}
    if r['wenv'] != 'none':
        mid['env'] = {'K': {'K': 'fromwf'}, 'Kexpr': {'K': 'w-' + x('github.ref_type')}, 'typed': {'T': 1.10, 'N': None, 'K': False}}[r['wenv']]
    run = {}
    if r['wshell'] != 'none':
        run['shell'] = 'bash --noprofile --norc -e {0}' if r['wshell'] == 'custom' else r['wshell']
    if r['wwd'] != 'none':
        run['working-directory'] = {'dot': '.', 'sub': SUB, 'dots': './d/../d/'}[r['wwd']]
    if run:
        mid['defaults'] = {'run': run}
    files = {}
    dump = lambda d: yaml.dump(d, Dumper=ADumper if r['anchors'] == 'yes' else Dumper, sort_keys=False, allow_unicode=True, width=1000)
    if not called:
        J.update(consumers('main', None, None))
        files[f'w{nn}.yml'] = dump({**top, **mid, 'jobs': J})
        return files
    inp = {'val': {'type': 'string', 'default': 'defval3'}, 'tag': {'type': 'string', 'required': True}, 'num': {'type': 'number', 'default': 1.5}, 'flag': {'type': 'boolean', 'required': False}, 'q': {'type': 'string', 'default': 'calldef'}}
    outw = {'o1': {'value': x('jobs.main.outputs.o1')}, 'o2': {'value': {'plain': x('jobs.main.outputs.o2'), 'coalesce': x("jobs.main.outputs.o2 || 'none'"), 'json': x('toJSON(jobs.main.outputs)')}[r['cout']]}, 'list': {'value': x('jobs.main.outputs.list')}, 'r': {'value': x('jobs.main.result')}}
    tok = {'TOK': {'required': False}}
    callee = {**head, 'on': {'workflow_call': {'inputs': inp, 'secrets': tok, 'outputs': outw}}, **mid, 'jobs': J}
    files[f'_c{nn}.yml'] = dump(callee)
    w = {'tag': 't'}
    if r['cin'] == 'literal':
        w.update(val=val, num=2.50, flag=True, q='lit')
    elif r['cin'] == 'expr':
        w.update(val=x('needs.top.outputs.val'), num=x("fromJSON('7')"), flag=x("github.event_name == 'push'"), q=x("format('{0}!', github.event_name)"))
    if r['call'] == 'matrix':
        w['tag'] = x('matrix.t')
    c = {'needs': 'top', 'uses': f'./.github/workflows/_c{nn}.yml', 'with': w}
    if r['callif'] != 'none':
        c['if'] = {'expr': "github.event_name == 'push' && needs.top.outputs.val != ''", 'always': 'always()'}[r['callif']]
    if r['callperm'] == 'contents':
        c['permissions'] = {'contents': 'read'}
    if r['csec'] == 'inherit':
        c['secrets'] = 'inherit'
    elif r['csec'] == 'map':
        c['secrets'] = {'TOK': 'mh-dummy-tok'}
    if r['call'] == 'matrix':
        c['strategy'] = {'matrix': {'t': ['m1', 'm2']}, 'fail-fast': False}
    if r['call'] == 'nested':
        files[f'_m{nn}.yml'] = dump({'on': {'workflow_call': {'inputs': inp, 'secrets': tok, 'outputs': {k: {'value': x('jobs.inner.outputs.' + k)} for k in outw}}}, 'jobs': {
            'inner': {'uses': f'./.github/workflows/_c{nn}.yml', 'with': {k: x('inputs.' + k) for k in inp}, **({'secrets': 'inherit'} if r['csec'] == 'inherit' else {'secrets': {'TOK': x('secrets.TOK')}} if r['csec'] == 'map' else {})}}})
        c['uses'] = f'./.github/workflows/_m{nn}.yml'
    T = {'top': J['pre'], 'call': c}
    T.update(consumers('call', None, None))
    files[f'w{nn}.yml'] = dump({**top, **mid, 'jobs': T})
    return files


JS = '''const fs = require('fs'), e = process.env;
const p = (k, v) => console.log('DIFF::' + k + '=' + String(v).replace(/\\n/g, '|'));
const main = () => {
  p('node.a', JSON.stringify(e['INPUT_A']) + ' ' + JSON.stringify(e['INPUT_B-C']) + ' ' + JSON.stringify(e['INPUT_D']));
  p('node.K', (e.K === undefined ? 'unset' : e.K) + ' ' + (e.GITHUB_ACTION_PATH ? 'ap' : '') + ' ' + process.cwd().replace(e.GITHUB_WORKSPACE, 'W'));
  fs.appendFileSync(e.GITHUB_OUTPUT, 'v<<Q\\n' + (e.INPUT_A || 'none') + '\\nQ\\n');
  fs.appendFileSync(e.GITHUB_ENV, 'MH_NODE=set\\n');
  fs.appendFileSync(e.GITHUB_STATE, 's<<Q\\n' + (e.INPUT_A || 'none') + '\\nQ\\n');
};
'''
ACTIONS = {
    'mhfail/action.yml': "name: mhfail\ndescription: d\nruns:\n  using: node24\n  main: main.js\n  post: post.js\n",
    'mhfail/main.js': "console.log('::error::from node'); console.log('DIFF::fail.node=1'); process.exitCode = 4;\n",
    'mhfail/post.js': "console.log('DIFF::fail.nodepost=1');\n",
    'mhmain/action.yml': "name: mhmain\ndescription: d\ninputs:\n  a: {description: d}\n  B-c: {description: d, default: bdef}\n  d: {description: d, default: '${{ github.event_name }}'}\noutputs:\n  v: {description: d}\nruns:\n  using: node24\n  main: main.js\n",
    'mhmain/main.js': JS + 'main();\n',
    'mhpost/action.yml': "name: mhpost\ndescription: d\ninputs:\n  a: {description: d}\n  B-c: {description: d, default: bdef}\n  d: {description: d, default: '${{ github.event_name }}'}\noutputs:\n  v: {description: d}\nruns:\n  using: node24\n  main: main.js\n  post: post.js\n",
    'mhpost/main.js': JS + 'main();\n',
    'mhpost/post.js': JS + "p('nodepost.s', e.STATE_s + ' ' + (e.K === undefined ? 'unset' : e.K) + ' ' + e.INPUT_A + ' ' + (e.MH_NODE || 'unset') + ' ' + (e.MH_E1 || 'unset'));\n",
    'mhpostif/action.yml': "name: mhpostif\ndescription: d\ninputs:\n  a: {description: d}\n  B-c: {description: d, default: bdef}\nruns:\n  using: node24\n  main: main.js\n  post: post.js\n  post-if: failure()\n",
    'mhpostif/main.js': JS + 'main();\n',
    'mhpostif/post.js': JS + "p('nodepost.if', 'failure ' + e.STATE_s);\n",
    'mhcomp/action.yml': '''name: mhcomp
description: d
inputs:
  a: {description: d, default: 'def ${{ github.event_name }}'}
  mode: {description: d, default: ''}
outputs:
  o: {description: d, value: '${{ steps.s1.outputs.o }}'}
  w: {description: d, value: '${{ steps.s2.outcome }}/${{ steps.s2.conclusion }}/${{ steps.s3.outcome }}'}
runs:
  using: composite
  steps:
    - id: s1
      shell: sh
      env: {A: '${{ inputs.a }}', K1: '${{ env.K }}', CX: '${{ env.CE }}'}
      run: |
        printf 'DIFF::comp.a=%s\\n' "$(printf %s "$A" | tr '\\n' '|')"
        printf 'DIFF::comp.K=%s\\n' "${K-unset} $K1 ${CE-unset} $CX $(pwd | sed "s#^$GITHUB_WORKSPACE#W#") ${INPUT_A-noinput}"
        { echo "o<<__D"; printf '%s\\n' "$A"; echo "__D"; } >> "$GITHUB_OUTPUT"
        echo "MH_COMP=1" >> "$GITHUB_ENV"
    - id: s2
      if: inputs.mode != ''
      shell: sh
      continue-on-error: ${{ inputs.mode == 'innercoe' }}
      run: exit 6
    - id: s3
      shell: sh
      working-directory: d
      run: |
        printf 'DIFF::comp.s3=%s\\n' "$(pwd | sed "s#^$GITHUB_WORKSPACE#W#") $MH_COMP ${{ steps.s2.outcome }}"
    - if: failure()
      shell: sh
      run: |
        echo "DIFF::comp.onfail=${{ job.status }}"
''',
    'mhnest/action.yml': '''name: mhnest
description: d
inputs:
  a: {description: d, default: nestdef}
outputs:
  o: {description: d, value: '${{ steps.in.outputs.o }}'}
  w: {description: d, value: '${{ steps.n.outputs.v }}'}
runs:
  using: composite
  steps:
    - id: in
      uses: ./.github/actions/mhcomp
      with: {a: '${{ inputs.a }}'}
    - id: n
      uses: ./.github/actions/mhpost
      with: {a: '${{ steps.in.outputs.o }}'}
    - if: always()
      shell: sh
      env: {A: '${{ inputs.a }}'}
      run: |
        printf 'DIFF::comp.nest=%s\\n' "$(printf %s "$A" | tr '\\n' '|') ${{ steps.in.outcome }} ${{ steps.n.outcome }} ${{ job.status }}"
''',
    'mhdock/action.yml': "name: mhdock\ndescription: d\ninputs:\n  a: {description: d}\noutputs:\n  v: {description: d}\nruns:\n  using: docker\n  image: Dockerfile\n  env: {FIXED: 'f ${{ inputs.a }}'}\n",
    'mhdock/Dockerfile': 'FROM alpine:3.20\nCOPY run.sh /run.sh\nENTRYPOINT ["/bin/sh", "/run.sh"]\n',
    'mhdock/run.sh': '''p(){ printf 'DIFF::%s=%s\\n' "$1" "$(printf %s "$2" | tr '\\n' '|')"; }
p dact.a "$INPUT_A"
p dact.K "${K-unset} ${DE-unset} $(pwd) $# ${FIXED-unset}"
p dact.f "$(cat d/a.txt) ${MH_E1-unset}"
{ echo "v<<__D"; printf '%s\\n' "$INPUT_A"; echo "__D"; } >> "$GITHUB_OUTPUT"
echo "MH_DOCK=1" >> "$GITHUB_ENV"
''',
    'mhimg/action.yml': "name: mhimg\ndescription: d\ninputs:\n  a: {description: d}\noutputs:\n  v: {description: d}\nruns:\n  using: docker\n  image: docker://alpine:3.20\n  entrypoint: /bin/sh\n  args: ['.github/actions/mhdock/run.sh']\n",
    'mhargs/action.yml': "name: mhargs\ndescription: d\ninputs:\n  a: {description: d}\noutputs:\n  v: {description: d}\nruns:\n  using: docker\n  image: docker://alpine:3.20\n  entrypoint: /bin/sh\n  args:\n    - .github/actions/mhdock/run.sh\n    - ${{ inputs.a }}\n    - ''\n    - last one\n",
}
FILES = {'d/a.txt': 'alpha\n', 'd/e f/b.txt': 'beta ü\n', 'd/e f/c.md': '# c\n', 'd/ef/x.txt': 'x\n', 'co/t.txt': 'orig\n', 'src/s.txt': 's\n',
         '.github/m.json': json.dumps({'problemMatcher': [{'owner': 'mh', 'pattern': [{'regexp': '^([^:\\s]+):(\\d+)(?::(\\d+))?: (error|warning): (.*)$', 'file': 1, 'line': 2, 'column': 3, 'severity': 4, 'message': 5}]}]}, indent=1) + '\n'}


def write(fx, rows, seed):
    d = os.path.join(ROOT, 'fixtures', fx)
    if os.path.isdir(d):
        shutil.rmtree(d)
    for k, v in {**FILES, **{'.github/actions/' + a: t for a, t in ACTIONS.items()}}.items():
        f = os.path.join(d, k)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        open(f, 'w', encoding='utf-8').write(v)
    os.makedirs(d + '/.github/workflows')
    for n, r in rows:
        for k, v in build(r, n, random.Random(f'{seed}-{n}')).items():
            open(f'{d}/.github/workflows/{k}', 'w', encoding='utf-8-sig' if r['eol'] == 'bom' else 'utf-8', newline='\r\n' if r['eol'] == 'crlf' else '\n').write(v)


if __name__ == '__main__':
    pf, seed, per = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    rows, U, left = array(seed)
    cov = set().union(*[pairs(r) for r in rows]) & U
    print(len(NAMES), 'features', sum(map(len, F.values())), 'values', len(rows), 'rows', len(U), 'pairs that can be combined,', len(cov), 'covered', len(left), 'left', sorted(left)[:5])
    json.dump(rows, open(os.path.join(ROOT, 'findings', f'mh_rows_{pf}.json'), 'w'), indent=0)
    for i in range(0, len(rows), per):
        write(f'{pf}{i // per + 1}', [(j, rows[j]) for j in range(i, min(i + per, len(rows)))], seed)
        print(f'{pf}{i // per + 1}', i, min(i + per, len(rows)) - 1)
