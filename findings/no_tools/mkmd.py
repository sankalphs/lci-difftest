"""NO: writes findings/no.md from issues-no.json and the tables below"""
import json, os
R = '/path/to/lci-difftest/'; I = json.load(open(R + 'findings/issues-no.json')); U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
DUP = {
 'no1': 'dd.py `was not found for`, `python+3.8`, `python+3.9`, `26.04`, and issues-*.json up to #1163: none. #486, #363 and #55 (closed) are about version texts and architectures, #933 (open) is the same kind for setup-go@v1.',
 'no2': '`npm+wrapper`, `nodePrefix`, `NPM_CONFIG_PREFIX`: #1140 (nvm refuses the variable) and #595 (closed) come from the same commit, not this.',
 'no3': '#158 (closed, other events), #1156 (input `type:` and `options:`), no issue for a key directly below `workflow_dispatch:` or for `workflow_run.paths`.',
 'no4': '#204 and #776 (closed) cover other name cases.',
 'no5': '`HOME`, `hatch`, `pipenv`, `virtualenvs`: only nd4 (poetry with `virtualenvs.create false`). ADR 0087 lists files in `$HOME` as a known gap in general.'}
o = ['# NO: real packages with their own workflows, lci main e0abca6', '',
'Linux only (Ubuntu 24.04 host, 4 CPUs, root, behind a proxy). Scripts: `findings/no_tools/`.', '',
'**Collection.** 1,468 package names tried, 458 have workflows (144 crates, 164 Go modules, 86 PyPI, 43 npm, 21 gems), 865 workflow files. 286 of them fit licence and size and have at least one job with allowed actions only. Packagist: not read (its archives are on a host that this environment refuses).', '',
'**Rank by number of projects:** no1 24, #933 4, no4 4 (+1), no5 3, no2 2, no3 1.', '']
for x in I:
    n = x['key'][2:]
    o += [f"## {n}. {x['title']}", '', f"- Key {x['key']}. Fixture `{x['fx']}`. OS: linux.", f"- Duplicate check: {DUP[x['key']]}", '', x['body'].split('\n\nFound by')[0], '']
W = {
 'no-g-ff3': 'difference: `actions/setup-go@v1` fails on GitHub, #933 (comment no_c933.md)', 'no-n-reusify': 'difference: no2 (leg 4.x)', 'no-p-reqmock': 'difference: no1 (job oldest, Python 3.8). lci then fails one test that reads the CA variable of this host (environment)',
 'no-p-config': 'job lint: pydoctor cannot read docs.python.org (environment); both test legs match', 'no-p-waitress': 'docs: docs.python.org (environment); test and coverage: 3 tests need IPv6, which this host does not have (environment); lint matches (red on both)',
 'no-p-zipp': '3 jobs: the stdlib `test` package (#756) comes from www.python.org, refused here (environment); docs: docs.python.org (environment); diffcov red on both',
 'no-p-typing': 'docs: intersphinx hosts refused (environment); 5 of 6 jobs match, with the artifact hand-over', 'no-p-more': 'leg 3.11 red on both at the same step; fail-fast cancels leg 3.13 in lci before it starts, on GitHub it had ended (timing)',
 'no-p-environ': '4 of 6 jobs match; I stopped the run (tox environments of 1.8 GB, over my disk limit), so 3.13 and lint are not compared', 'no-min-stepname': 'the harness strips names, so it says MATCH; the raw names differ: no4',
 'no-min-dispsec': 'no3', 'no-min-dispkeys': 'no3', 'no-onkeys': 'no3 (5 files) and #1156 (1 file); 13 other files match', 'no-min-node4': 'no2', 'no-min-py39': 'no1', 'no-pyver': 'no1; 3.6 and 3.7 are not available to lci here: reported as version gap', 'no-pyver2': 'version gaps reported by lci (2.7, 3.5, 3.16, PyPy: hosts refused here); no silent difference',
 'no-n-uri': 'MATCH, red on both with the same failed tests', 'no-p-ref': 'MATCH, `style` red on both (18 errors)', 'no-g-ff4': 'MATCH, red on both (gofmt)', 'no-g-gointernal': 'MATCH, red on both', 'no-g-lo': 'MATCH, red on both (does not compile)', 'no-r-tar': 'MATCH, red on both (tests/archives is not in the package); `required-checks` too', 'no-p-environ ': ''}
B = {'no-g-semver-bug': 'wrong condition in the source', 'no-n-json-bug': 'safe mode returns the object', 'no-p-tenacity-bug': '`>=` to `>`', 'no-n-exit-bug': 'removeListener call removed; the tests of the project do not see it', 'no-n-trans-bug': 'null check changed', 'no-n-trans-rm': 'a test fixture file removed', 'no-p-hatchvcs-bug': 'option name changed; the tests of the project do not see it', 'no-r-crc-bug': 'wrong constant', 'no-p-config-bug': '`any` to `all`', 'no-p-hatchvcs-dep': 'a dependency removed from pyproject.toml: **false green in all runs, no5**', 'no-min-envhome-b': 'no5', 'no-min-envhome-a': 'the start state for no5'}
o += ['## Fixture runs', '', '| fixture | GitHub runs | jobs | result |', '|---|---|---|---|']
for f in sorted(os.listdir(R + 'fixtures')):
    if not f.startswith('no-') or f in B: continue
    p = R + f'out/{f}/gh.json'
    if not os.path.exists(p): continue
    g = json.load(open(p)); r = g['runs']; o.append(f"| {f} | {' '.join(U + str(x['id']) if i == 0 else str(x['id']) for i, x in enumerate(r[:4]))}{' ...' if len(r) > 4 else ''} | {len(g['jobs'])} | {W.get(f, 'MATCH')} |")
o += ['', 'Bug fixtures, compared with `bugrun.py` in one clone: green run with the cache on, the edit uncommitted, committed, the same again, `--isolate`:', '', '| fixture | edit | GitHub run | GitHub | lci |', '|---|---|---|---|---|']
S = json.load(open(R + 'findings/no_tools/bug_results.json'))
for f, e in B.items():
    g = json.load(open(R + f'out/{f}/gh.json')); red = any(v['conclusion'] != 'success' for v in g['jobs'].values())
    o.append(f"| {f} | {e} | {U}{g['runs'][0]['id']} | {'red' if red else 'green'} | {S.get(f, '')} |")
o += open(R + 'findings/no_tools/notes.md').read().split('\n')
open(R + 'findings/no.md', 'w').write('\n'.join(o))
