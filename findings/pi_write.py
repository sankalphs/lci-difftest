"""Writes findings/pi.md, issues-pi.json and pi_c<N>.md. Usage: python3 findings/pi_write.py"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def fx(path):
    return open('%s/fixtures/%s' % (ROOT, path)).read().rstrip()
def repro(f):
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {f}   # pushes fx/{f}, runs lci, compares
# or by hand
git clone -q -b fx/{f} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{f}
lci run --json --os-policy strict --no-cache
```'''
I = []
def add(f, title, wf, exp, act, cause, ver, note=''):
    body = f'''{note}Minimal workflow (fixture `{f}`):

```yaml
{wf.strip()}
```

**Expected (GitHub):** {exp.strip()}

**Actual (lci):** {act.strip()}

**Likely cause:** {cause.strip()}

{repro(f)}

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). {ver.strip()}
'''
    I.append(dict(key='pi%d' % (len(I) + 1), fx=f, title=title, body=body, label='bug'))

W = '.github/workflows/'
add('pi-min-eager',
 'GitHub\'s server evaluates every argument of `case()`, `format()`, `contains()`, `startsWith()` and `endsWith()`; lci skips the ones it does not need, so `case(x == \'\', \'[]\', fromJSON(x))` in a matrix or job `if:` is green in lci and fails on GitHub',
 fx('pi-min-eager/' + W + 'main.yml'),
 f'''{U}51245779163 (`failure`). `DIFF::res=failure skipped skipped skipped success`: the `build` matrix fails because `fromJSON('')` is evaluated also when `case()` does not choose it; the jobs `gate`, `fmt` and `search` do not run. The same `case()` in a step `env:` (job `step`, runner rules) works.''',
 '''`DIFF::res=success success success success success`, exit 0. All jobs run: a false green for a common guard against an empty output.''',
 '''`internal/expr/rewrite.go`: `caseCall`, `formatCall` and `searchCall` always use the lazy rule of the runner. `joinCall` got a `server` branch in #830; these functions did not. `&&` and `||` are lazy on both sides and are right.''',
 '''138b83f2 behaves the same; 5b2d0a9 refuses `case()` at load, so this is not "(main only)".''',
 'Same class as #830, which covered only `join()`. ')
add('pi-min-callout',
 '`workflow_call` `outputs:` values are evaluated with the runner\'s expression rules; GitHub uses the server rules (duplicate JSON keys, hex, `toJSON` escapes, strict `fromJSON`)',
 '# c.yml (called)\n' + fx('pi-min-callout/' + W + 'c.yml') + '\n---\n# main.yml\n' + fx('pi-min-callout/' + W + 'main.yml') + '\n---\n# c2.yml, called by err.yml\n' + fx('pi-min-callout/' + W + 'c2.yml'),
 f'''{U}51245766667 and {U}51245766605 (`err.yml`):

| output value | GitHub | lci |
|---|---|---|
| `fromJSON('{{"env":"prod","ENV":"dev"}}').env` | `prod` (first key wins), job `prod` runs | `dev`, job `prod` is skipped |
| `0xFFFFFFFF` | `4294967295` | `-1` |
| `contains(toJSON('<b>'), 'u003c')` | `true` | `false` |
| `fromJSON('010')` | `10` | `8` |
| `fromJSON('NaN')` (`err.yml`) | the call is `failure`, no output | the call is `success`, output `NaN` |''',
 'the right column of the table.',
 '''`internal/runner/leg.go` `evalOutputs`, called by `callOutputs` (`internal/runner/runner.go`): the context is not passed through `planner.Server`. ADR 0183 lists the call outputs as "Not measured, so not changed"; this is the measurement. The values also still see `github.job` and `github.workspace` (fixture `pi-min-srvctx`, separate issue).''',
 '5b2d0a9 and 138b83f2 use the runner rules too, so this is not a regression.',
 'Rest of #825 and #315. ')
add('pi-min-withjson',
 'Call `with:` and `secrets:`: `toJSON()` keeps `<`, `>` and `&` in lci; GitHub writes `\\u003c`, `\\u003e`, `\\u0026` there as in every other server field',
 '# c.yml (called)\n' + fx('pi-min-withjson/' + W + 'c.yml') + '\n---\n# main.yml\n' + fx('pi-min-withjson/' + W + 'main.yml'),
 f'''{U}51245772627: `t` is `"\\u003cb\\u003e"`, `u` is `msg "a \\u0026 b"`, the secret has 16 characters, and the boolean input is `true`, so the called job runs.''',
 '''`t` would be `"<b>"`, `u` `msg "a & b"`. The boolean input is `false`, so the called job is skipped and `DIFF::call=skipped`. U+0085 also differs: raw in the `toJSON` of a GitHub `with:`, `\\u0085` in lci (fixture `pi-val`, ''' + U + '''51244086591).''',
 '''`internal/planner/plan.go` `callContext` sets `Context.RunnerJSON` for `with:`/`secrets:` on purpose (021e087, #825). The measurement behind it was wrong: it read a value that had been JSON-decoded once more. `RunnerJSON` can go.''',
 '5b2d0a9 and 138b83f2 give the same as main, so this is not a regression.',
 'Correction of one row of #825. ')
add('pi-min-srvjson',
 'Server `fromJSON` (matrix, job `if:`): lci refuses unquoted object names and text after the value, which GitHub accepts, and accepts raw control characters and a leading NBSP or form feed, which GitHub refuses',
 fx('pi-min-srvjson/' + W + 'main.yml'),
 f'''{U}51245793491: `DIFF::res=success success failure failure success` for `name`, `tail`, `esc`, `nbsp`, `step`.

- `name`: `{{include: [{{os: "ubuntu-latest"}}]}}` (unquoted names) is a good matrix.
- `tail`: text after the value (`{{...}} done`; also `[1] x`, `null x`, `[]x`) is ignored.
- `esc`: a raw control character in a string (an ESC colour code from a tool, U+0001) fails the matrix.
- `nbsp`: a NBSP or form feed before the value fails the matrix.''',
 '''`DIFF::res=failure failure success success success`. `name` and `tail` fail with "Unexpected symbol" (false red); `esc` and `nbsp` run (false green). Also: JSON nested 65 deep is accepted by GitHub's server (101 deep is refused), lci refuses 65 (fixture `pi-json`, ''' + U + '''51244092571, cases t69 and t70).''',
 '''`internal/expr`: the server reader `serverJSONText` of 6abcb1a. It is stricter than GitHub for names and for text after the value, and it does not check control characters and white space.''',
 '''`name` and `tail` are new since 6abcb1a: 138b83f2 runs both. 5b2d0a9 fails them as well (it had no lenient reader), so this is not "(main only)" against 5b2d0a9.''')
add('pi-min-order',
 '`fromJSON(x)[0]` loses the key order: `toJSON(fromJSON(list)[0])` is sorted, and a matrix from an index or `case()` gives legs with their values in the wrong order (`(x64, 3.12)`; GitHub `(3.12, x64)`)',
 fx('pi-min-order/' + W + 'main.yml'),
 f'''{U}51245785745: `DIFF::ix={{ "os": "ubuntu-latest", "arch": "x64" }}`, hash `cc4df65f5885`; the legs are `ix (3.12, x64)` and `cs (3.12, x64)`.''',
 '''`DIFF::ix={ "arch": "x64", "os": "ubuntu-latest" }`, hash `2a4cf28dbe34` (so a cache key made from it differs); the legs are `ix (x64, 3.12)` and `cs (x64, 3.12)`. `toJSON(fromJSON(list))` and `toJSON(case(...))` keep the order.''',
 '''`internal/expr/rewrite.go`: `orderedJSON` returns for an index that is not a string (a number, a computed index), and `ValueOrder`/`ObjectKeys` do not look into `case()`. ADR 0117 documents only the sorted order of `toJSON` of a context object, not this one.''',
 '''The index part is the same on 5b2d0a9 and 138b83f2; 5b2d0a9 refuses the file of the fixture because of `case()`. Not a regression.''',
 'Rest of the key-order fix of ADR 0117. ')
add('pi-min-srvctx',
 '`concurrency:`, `timeout-minutes`, `strategy.fail-fast`/`max-parallel`, call `with:`, `workflow_call` input defaults and outputs still see `github.job` and `github.workspace`; on GitHub both are null there',
 '# c.yml (called)\n' + fx('pi-min-srvctx/' + W + 'c.yml') + '\n---\n# main.yml\n' + fx('pi-min-srvctx/' + W + 'main.yml'),
 f'''{U}51246341901:

| field | GitHub | lci |
|---|---|---|
| `concurrency.group: ...-${{{{ github.job }}}}` in two jobs | same group: one job is cancelled (`groups=true`) | two groups, both run (`groups=false`) |
| `timeout-minutes: ${{{{ github.job == null && 5 \\|\\| 'x' }}}}` | `success` | `failure` |
| `fail-fast` / `max-parallel` | `false` / `2` | `false` / `1` |
| call `with:` and input default with `github.workspace` | `/dist`, `/def` (`true-true`) | the workspace path (`false-false`) |
| call outputs `github.job`, `github.workspace` | empty, `/dist` (`[][true]`) | `call`, the workspace path (`[call][false]`) |

The usual form is `concurrency: {{group: "${{{{ github.workflow }}}}-${{{{ github.job }}}}"}}`: `github.job` is empty there, so all jobs get the same group; lci gives each job its own.''',
 'the right column of the table.',
 '''#413 added `planner.ServerContext`, but only for `if:`, `name`, `runs-on`, `continue-on-error` and `strategy.matrix`. Other fields use `planner.Server` alone: `internal/runner/concurrency.go` `groupName`/`cancelValue`, `internal/runner/control.go` `jobMinutes`/`cancelMinutes`, `fail-fast`/`max-parallel` and `callContext` in `internal/planner/plan.go`, `evalOutputs` in `internal/runner/leg.go`.''',
 '5b2d0a9 and 138b83f2 print the same as main, so this is not a regression.',
 'Rest of #413. ')
add('pi-min-runname',
 '`run-name:` is evaluated with the runner\'s rules: `fromJSON(\'NaN\')`, `fromJSON(\'0x10\')` or a failing argument that is not needed runs in lci; GitHub refuses the run at start',
 '\n---\n'.join('# %s.yml\n%s' % (n, fx('pi-min-runname/%s%s.yml' % (W, n))) for n in ('nan', 'hex', 'lazy', 'join', 'text')),
 f'''the first four files end with `startup_failure` and no job: `nan` {U}51246347463, `hex` {U}51246347392, `lazy` {U}51246347340, `join` {U}51246347338. `text` ({U}51246347478) runs with the title `r "\\u003c" 4294967295`. Control `ctrl` with `fromJSON('010')`: {U}51246347465.''',
 'all files run, exit 0: a false green for a workflow that never starts on GitHub.',
 '''`builder.runName` in `internal/planner/plan.go` and `RunName` in `internal/runner/event.go` evaluate the text without `planner.Server`. Every other field that GitHub evaluates before the runner starts has the server rules (#315, #825).''',
 '138b83f2 runs all files too; 5b2d0a9 refuses `lazy.yml` because of `case()` and runs the others. Not a regression.',
 'Rest of #315. ')
def short(f):
    out = []
    for l in open('%s/fixtures/%s' % (ROOT, f)).read().rstrip().split('\n'):
        out.append(l if len(l) < 200 else l[:40] + ' ... (%d characters, %d UTF-8 bytes in this line)' % (len(l), len(l.encode())))
    return '\n'.join(out)
add('pi-min-explen',
 'The 21000 limit of a workflow `run:` with an expression counts UTF-8 bytes on GitHub\'s server; lci counts UTF-16 units, so a script with about 7000 Japanese characters is refused on GitHub and green in lci',
 '\n---\n'.join('# %s.yml\n%s' % (n, short('pi-min-explen/%s%s.yml' % (W, n))) for n in ('cjk', 'u01')),
 f'''GitHub refuses `cjk` ({U}51245806400) and `u01` ({U}51245807690) on the push, 0 jobs. Just under the limit in bytes they run: `cok` {U}51245809959, `u00` {U}51245810234. The same text without an expression runs: `raw` {U}51245809818. For ASCII text the limit is the same in lci and on GitHub.''',
 'all five files load and run, exit 0 (false green).',
 '''`internal/expr/template.go` `limits` uses `utf16Len` (7010f62). For fields of a workflow file the server counts bytes. The runner counts UTF-16 units: in an `action.yml`, a `run:` of about 20950 `é` works (fixture `pi-min-complen`), so the rule must depend on the side.''',
 '5b2d0a9 and 138b83f2 also run the files that GitHub refuses, so this is not a regression.',
 'Rest of #835. ')
add('pi-min-complen',
 'Composite action: a `run:` with an expression over 21000 characters runs in lci; GitHub fails the step (the limit is checked only for workflow files)',
 '# .github/actions/b/action.yml\n' + short('pi-min-complen/.github/actions/b/action.yml') + '\n---\n# .github/workflows/main.yml\n' + fx('pi-min-complen/' + W + 'main.yml'),
 f'''{U}51245798995: `DIFF::res=success failure success`. Action `a` (21000 characters as one `format()` expression) runs, `b` (21001) fails, `u` (over 21000 UTF-8 bytes, under 21000 UTF-16 units) runs.''',
 '''`DIFF::res=success success success`.''',
 '''`expr.LiteralAccess`, which calls `limits`, is called only from `internal/workflow/load.go`. `internal/workflow/action.go` does not check the values of an `action.yml`.''',
 '5b2d0a9 and 138b83f2 behave the same, so this is not a regression.',
 'Rest of #835. ')
add('pi-min-nullindex',
 '(low) Runner: the index of a null or a string is evaluated in lci: `github.event.nope[fromJSON(\'\')]` fails the step; GitHub gives null without reading the index',
 fx('pi-min-nullindex/' + W + 'main.yml'),
 f'''{U}51246949609: `DIFF::null=[][][]` and `DIFF::if=ran`. Only the last step fails, because its receiver is an array. (That step is the control; it fails on both.)''',
 '''the first step fails with `Invalid JSON: Unexpected end when reading JSON. Position 0.`, the `if:` of the second one fails too, and neither line is printed (false red).''',
 '''`internal/expr/rewrite.go` `floatIndexes`/`stringIndexes` leave the index to act, whose evaluator reads the index before it looks at the receiver. Only the runner is lazy here: in job `if:` and `strategy.matrix` GitHub evaluates the index and fails, as lci does (fixture `pi-lazy2`, ''' + U + '51245953644, and `pi-lazy`, ' + U + '51245227871).',
 '5b2d0a9 and 138b83f2 fail the step too, so this is not a regression.')
add('pi-min-depthops',
 '(low) Expression depth 50: GitHub adds one level for each open `||` and each open `&&` group; lci counts none, so 49 parentheses around `a || b` load in lci only',
 '# or49.yml: 49 parentheses\n' + fx('pi-min-depthops/' + W + 'or49.yml') + '\n---\n# mix48.yml: 48 parentheses\n' + fx('pi-min-depthops/' + W + 'mix48.yml'),
 f'''refused on the push with 0 jobs, while one level less runs:

| shape, N parentheses around it | last that runs | first refused |
|---|---|---|
| `false \\|\\| true` | 48: {U}51245831299 | 49: {U}51245828805 |
| `false \\|\\| 1 == 1` | 48: {U}51245830725 | 49: {U}51245823658 |
| `false \\|\\| true && 1 == 1` | 47: {U}51245831169 | 48: {U}51245820142 |
| `false \\|\\| !false` | 47: {U}51245830805 | 48: {U}51245816927 |
| `1 == 1` (no level for a comparison) | 49: {U}51245830792 | - |

Nested `(false || (false || ...` is refused from 25 levels ({U}51245821762), nested `(false || true && (...` from 17 levels ({U}51245815117).''',
 '32 of the 33 files of the fixture load and run. lci refuses only `not49` (49 parentheses around `false || !false`), because it counts the `!`.',
 '''`internal/expr/template.go` `limits`: "A binary operator or a comma ends the ! operators and the chain", but it adds no level for the operator itself (43fc57a, #836).''',
 '5b2d0a9 and 138b83f2 also run the files that GitHub refuses, so this is not a regression.',
 'Rest of #836. ')
add('pi-min-actkeys',
 '(low) `action.yml` keys are compared with the server\'s lower-case rule: composite `env:` `TEMP_K` + `TEMP_` with U+212A (Kelvin sign) is refused in lci and runs on GitHub; outputs `o\u03a3` + `o\u03c2` run in lci and are refused on GitHub',
 '# .github/actions/a/action.yml (the second key ends with U+212A KELVIN SIGN)\n' + fx('pi-min-actkeys/.github/actions/a/action.yml') + '\n---\n# .github/actions/b/action.yml\n' + fx('pi-min-actkeys/.github/actions/b/action.yml') + '\n---\n# .github/workflows/main.yml\n' + fx('pi-min-actkeys/' + W + 'main.yml'),
 f'''{U}51246955218: `DIFF::kelvin=2` and `DIFF::res=success failure`. The runner reads `action.yml` and compares keys in upper case: action `b` fails with `'o\u03c2' is already defined`.''',
 '''`DIFF::res=failure success`: action `a` fails with `config.workflow_invalid: 'TEMP_K' is already defined`, and action `b` prints `DIFF::sigma=ran`.''',
 '''`internal/workflow/action.go` (the two "is already defined" checks) uses the same fold as workflow files. #841 and #851 made this split for matrix keys and for `env:`/`with:`/`outputs:` of a workflow, not for `action.yml`.''',
 '5b2d0a9 and 138b83f2 print the same, so this is not a regression.',
 'Rest of #851. ')
json.dump(I, open(ROOT + '/findings/issues-pi.json', 'w'), indent=1, ensure_ascii=False)

C = {
36: f'''Still open on main e0abca6 (Linux, Ubuntu 24.04): when all jobs of the called workflow are skipped, lci drops the outputs of the call; GitHub evaluates them.

Fixture `pi-min-skipout`, run {U}51246716490. The called workflow has one job `dep` with `if: inputs.deploy` (false) and these outputs:

```yaml
outputs:
  url: {{value: "${{{{ jobs.dep.outputs.url || 'none' }}}}"}}
  res: {{value: "${{{{ jobs.dep.result }}}}"}}
```

- GitHub: `needs.call.result` = `skipped`, `url` = `none`, `res` = `skipped`; a job with `if: always() && needs.call.outputs.url == 'none'` runs.
- lci: both outputs are empty and that job is skipped (`skip:if-false`).

`callConclusion` (`internal/runner/runner.go`) marks the call as skipped, and `callOutputs` is not called. 5b2d0a9 and 138b83f2 do the same.
''',
81: f'''More `fromJSON` text that GitHub's runner accepts and lci main e0abca6 refuses (step `env:`, runner rules). Fixture `pi-json2`, run {U}51245947820:

| text | GitHub | lci |
|---|---|---|
| `[1,,2]` | `[1, "", 2]` | step fails |
| `new Date(1)` | the string `new Date(\\n  1\\n)` | step fails |
| `-01` | `-1` | step fails |
| `,` | `""` | step fails |

The other 80 texts of the fixture agree. Only `[1,,2]` is likely in real workflows (a list built with a loop in a shell script).
''',
594: f'''Negative zero under the server rules, still open on main e0abca6 (Linux). Fixture `pi-min-negzero`, run {U}51246943464:

| field | GitHub | lci |
|---|---|---|
| job `if: startsWith(fromJSON('-0.0'), '-')` | false, job skipped | true, job runs |
| matrix value `n${{{{ fromJSON('-0.0') }}}}` | `n0` | `n-0` |
| matrix value `${{{{ toJSON(fromJSON('[-0.0]')) }}}}` | `[ 0 ]` | `[ -0 ]` |
| call `with:` `x${{{{ fromJSON('-0.0') }}}}` | `x0` | `x-0` |
| call `with:` `${{{{ -0.0 }}}}` (whole value, string input) | `-0` | `0` |

A whole-value `${{{{ fromJSON('-0.0') }}}}` in a `with:` is `-0` on both. The last row is new since 138b83f2, which gave `-0`.
'''}
for n, t in C.items():
    open('%s/findings/pi_c%d.md' % (ROOT, n), 'w').write(t)

md = ['''# PI: server expression rules against runner expression rules, lci main e0abca6

Linux only (Ubuntu 24.04 host). Expected values are measured on GitHub. Main question: does each field use the right set of rules
after ADR 0181, 0183 and 0184. Tools: `findings/pi_gen.py` (tables of cases, `val json srv ord ifs lim lazy ctx`),
`findings/pi_loc.py <fixture> [lci]` (local run without a push, also for old builds), `findings/pi_cmp.py <fixture>` (all markers side by
side), `findings/pi_write.py` (writes this file, `issues-pi.json` and `pi_c<N>.md`).
''']
for n, i in enumerate(I, 1):
    md.append('## %d. %s\n\n- Key %s. OS: linux.\n- Duplicate check: `dd.py` over titles and bodies and issues #859-#893; no issue covers it (related closed issues are named in the text).\n\n%s' % (n, i['title'], i['key'], i['body']))
def cnt(f):
    p = '%s/out/%s/report.md' % (ROOT, f)
    g = json.load(open('%s/out/%s/gh.json' % (ROOT, f)))
    r = [str(x['id']) for x in g['runs']]
    n = sum(l.startswith('- ') and 'MATCH' not in l for l in open(p))
    return ('MATCH' if not n else '%d report lines differ' % n), (', '.join(r) if len(r) < 7 else '%d runs, first %s' % (len(r), r[0]))
D = {'val': '122 expressions in 8 fields', 'json': '80+ JSON texts for `fromJSON` in matrix and steps', 'json2': 'the same texts, steps with `if: always()`',
 'srv': 'values in `with:`, `secrets:`, matrix, outputs, run-name', 'ord': 'key order', 'if': '113 typical conditions as job `if:`, step `if:` and boolean input',
 'lim': '39 files at the length and depth limits', 'real1': 'monorepo workflow with path filter and dynamic matrix', 'real2': 'PR workflow with planted Go and Node bugs, matrix from outputs, release conditions, gate job',
 'lazy': 'which arguments are evaluated (server and runner)', 'lazy2': 'the same, steps with `if: always()`', 'ctx': '`github.*` runner values in server fields', 'key': 'keys that differ only in case',
 'types': 'typed inputs through two call levels', 'types2': '46 values of the wrong or right type in five server fields'}
md.append('## Fixtures\n\n| fixture | what | linux | GitHub runs |\n|---|---|---|---|')
nf = 0
for f in sorted(os.listdir(ROOT + '/fixtures')):
    if f.startswith('pi-'):
        nf += 1
        a, r = cnt(f)
        w = D.get(f[3:]) or next(('finding %s' % i['key'] for i in I if i['fx'] == f), 'comment')
        md.append('| `%s` | %s | %s | %s |' % (f, w, a, r))
md[-nf - 1:] = ['\n'.join(md[-nf - 1:])]
md.append(f'''## Comment candidates

- #36 (`pi_c36.md`): outputs of a call whose jobs are all skipped are still empty.
- #81 (`pi_c81.md`): four more texts that the runner's `fromJSON` accepts.
- #594 (`pi_c594.md`): negative zero in server fields.

## Notes

- Step `with:` key expression: `${{{{ format('M{{0}}','SG') }}}}` beside `msg` fails on GitHub ("'MSG' is already defined"); lci does not evaluate the key and runs the step (`pi-key`, {U}51245873071). #105 already has a comment that these keys are not evaluated.
- `types2` case ro02, `runs-on: ${{{{ needs.x.outputs.list }}}}` without `fromJSON`: GitHub waits for ever for a runner with the label `["ubuntu-latest"]` (run cancelled by hand, {U}51246484531); lci takes it as a custom label and runs on the host. That is the documented rule for unknown labels (ADR 0008, 0025), so it is not a finding. A `note` for a label that looks like a JSON array would help.
- The harness `gh.json` of `pi-if` misses skipped jobs after page 1 of the API; that fixture was compared with `gh api --paginate`.
- The report line counts above are not counts of bugs: one leg name that differs gives several lines.

## Checked and matching

- 113 conditions (typical release, branch, label, path filter and matrix conditions) as job `if:`, step `if:` and boolean call input: all but one (c076, `case()`, pi1).
- Number, comparison, `format`, `contains`, `join`, `hashFiles`-free string functions in job `env:`, job `outputs:`, step `env:`, composite values.
- `pi-real2`: every marker, leg name and job result, with the planted bugs (a Go panic, a JavaScript text sort) found on both.
- `pi-types2`: 45 of 46 type cases of `timeout-minutes`, `continue-on-error`, `max-parallel`, `fail-fast`, `runs-on`.
- `pi-types`: number and boolean inputs through two call levels, except the skipped call outputs (#36).
- Expression length for ASCII text, also the double count of quotes and braces; depth of calls, indexes, `!` and property chains.

## Ruled out

- Order of `needs`, `matrix` and other context objects in `toJSON`: documented (ADR 0117).
- `toJSON(github.<field that only the runner sets>)` null against `""`: #207.
- `github.repository_visibility`: needs the API, environment gap.
''')
open(ROOT + '/findings/pi.md', 'w').write('\n\n'.join(md).rstrip() + '\n')
print(len(I), 'issues', nf, 'fixtures')
