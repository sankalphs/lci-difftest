"""Writes findings/na.md, issues-na.json and na_c<N>.md. MINIRUN = conclusion text of the slow run."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); B = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def y(fx, *fs):
    o = ''
    for f in fs:
        t = open('%s/fixtures/%s/%s' % (R, fx, f)).read().rstrip()
        o += ('`%s`:\n\n' % f if len(fs) > 1 else '') + '```yaml\n' + t + '\n```\n\n'
    return 'Minimal workflow (fixture `%s`):\n\n' % fx + o
def rep(fx): return '\n**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all %s   # pushes fx/%s, runs lci, compares\n# or by hand\ngit clone -q -b fx/%s https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/%s\nlci run --json --os-policy strict --no-cache\n```\n' % ((fx,) * 4)
V = '\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
W = '.github/workflows/main.yml'
I = [
{'key': 'na1', 'fx': 'na-min-filterop', 'title': "(main only for `&&`) An object filter that `&&`, `||` or `case()` returns loses its filter: `contains((cond && needs.*.outputs || fromJSON('[]')).image, 'web-7')` is false, so a gate job is skipped (GitHub: true)", 'label': 'bug', 'body':
y('na-min-filterop', W) + "**Expected (GitHub):** " + B + """51279013230. The value of `X.*` stays a filtered array when `&&`, `||` or `case()` returns it, so a property after the parentheses is read from each item: `and=api-1 web-7`, `or=api web`, `case=api web`, `index=[ "go", "node" ]`, `star=go make node`, `gate=ran`, and the job `srv` runs.

**Actual (lci):** `and`, `or` and `case` are empty, `index=[ "go", "make" ]` (the first item, not the first entry of each item), `star=Array Array`; the step `gate` and the job `srv` are skipped (`skip:if-false`), exit 0. Parentheses alone work: `(needs.*.outputs).image` (`control`) is right.

It happens in steps and in the fields that GitHub's server evaluates. All three realistic workflows of this round hit it: in `na-real2` (""" + B + """51379491901) the release gate runs on GitHub and finds a missing changelog entry, in lci the gate is skipped and the run is green; in `na-real1` (""" + B + """51379477980) a plan step prints an empty list and the build matrix does not run; in `na-real3` (""" + B + """51379503305) a list of folders is empty.

**Likely cause:** `internal/expr/rewrite.go:wildcards`. It replaces `X.*` with a plain `fromJSON('[...]')` literal and continues the chain only over parentheses that hold the filter alone (`(X.*).name`, #214). With an operator or `case()` between the filter and the closing parenthesis the literal is an ordinary array for `arrayProperties` (its `.name` is null), for an index and for the next `.*`.
""" + rep('na-min-filterop') + V + "On 5b2d0a9 (without the two `case()` lines, which it refuses) `and`, `gate` and `srv` are as on GitHub, so these are main only; `or`, `index` and `star` are wrong there too."},
{'key': 'na2', 'fx': 'na-min-hashcall', 'title': "A part of an expression that calls `hashFiles()` gets none of lci's GitHub rules: `fromJSON(format('{\"os\":\"{0}\",\"lock\":\"{1}\"}', runner.os, hashFiles('lock'))).*` is the object, not its values (cache key `Object`, wrong `if:`)", 'label': 'bug', 'body':
y('na-min-hashcall', W) + "**Expected (GitHub)** and **actual (lci)**, " + B + """51279020439:

| marker | GitHub | lci |
|---|---|---|
| A `join(fromJSON(format(..hashFiles..)).*, '-')` | `Linux-` | `Object` |
| D `toJSON(fromJSON(format(..)))` | keys in the order of the text | keys sorted |
| E `.nope` of an array | `null` | `[ null ]` |
| F `join()` of an object | empty | `Object` |
| H keys that differ in case, `.LOCK` | `b` (the last) | `a` |
| I `.*[0]` | `[ 1, "" ]` | `[ 1, 2 ]` |
| K `[1]` on an object with the key `1` | `"one"` | `null` |
| L `join(list, fromJSON('[]'))` | `a,b` | `aArrayb` |
| M `[env.IDX]`, null there (a step does not see its own `env:`) | `a` | empty |
| step `if: contains(fromJSON(..hashFiles..).*, '')` | runs | skipped |
| `fromJSON(format('["a","b{0}"]', hashFiles('no')))[env.I]` with `I: '1'` in the job `env:` | `b` | step fails: "an array or object is not a string" |

The last row is from fixture `na-min-hashindex` (""" + B + """51380257365), where the same two indexes without `hashFiles` are right in lci. B, C, G and J agree. Without `hashFiles()` in the part (marker G) lci is right.

So a cache key that is built this way is the text `Object` for every lock file (a stale cache hit, false green), and a guard for a missing lock file does not run. The realistic workflow `na-real3` (""" + B + """51379503305) has it: the step "Every package with a lock" runs in lci although one lock is missing (GitHub skips it).

**Likely cause:** `internal/expr/rewrite.go:skipEval` returns true for each part that calls `hashFiles`, to avoid a second walk of the workspace; then `wildcards`, `arrayProperties`, `floatIndexes`, `stringIndexes`, `joinCall`, `fromJSONCall` and `orderedJSON` leave the part to act. #213 is the same place for a compare and for `toJSON` (fixed there). A fix for all: evaluate each `hashFiles(...)` call once, before the rewrites, and put its result into the text as a literal, where it is certain to be evaluated.

A random test (each scalar in a generated expression replaced by the same value through `hashFiles`) changes the result of 12.5 % of the expressions (5,983 of 47,622); all that were read fall into the rows above.
""" + rep('na-min-hashcall') + V + "5b2d0a9 has the same results except G (`-Linux`) and H (`b`, as GitHub), so H is main only."},
{'key': 'na3', 'fx': 'na-min-matrixinf', 'title': "A job with an infinite or NaN number in its contexts (`matrix: {tol: [0.5, .inf]}`, `.nan`, a call input `limit: .inf`) runs green in lci; on GitHub the runner is lost and the job fails after about 45 minutes", 'label': 'bug', 'body':
y('na-min-matrixinf', W, '.github/workflows/c.yml') + "**Expected (GitHub):** " + B + """51379785657. `test (0.5)` and `test (.inf)` (the string) end in a few seconds. The legs with a number that is not finite (`.inf`, `.nan`, `${{ Infinity }}`), `nested` (`-.inf` inside an object) and `call / c` (a number input) @MINI@

> The hosted runner lost communication with the server. Anything in your workflow that terminates the runner process, starves it for CPU/Memory, or blocks its network access can cause this error.

It is not a random failure of a runner: """ + B + """51281120348 (ended; `na-s2`, a matrix with `${{ Infinity }}`; the repeat """ + B + """51377374312 hangs in the same leg), """ + B + """51281114445 (ended; `na-places`, `.inf`, `-.INF`, `.nan`) and """ + B + """51376956895 (`na-inf`: only the legs `inf`, `ninf`, `nan` and `over`, which is `1e400`, hang; the legs with a date, a large integer, a list and an object passed).

**Actual (lci):** all jobs are green in about a second, with no gap or warning (`DIFF::leg1=Infinity`, `leg2=NaN`, `nested=-Infinity`, `call=Infinity`, `results=success success success`): false green for a workflow that costs 45 minutes per leg on GitHub.

**Likely cause:** nothing checks for it: `internal/planner/matrix.go` (matrix values) and the reader of call inputs keep the number. GitHub sends the contexts to the runner as JSON, which has no such number; the guess is that the runner cannot read the job message (not verified, GitHub gives no log). lci could report a gap or an error that names the value; quotes (`'.inf'`) are the way out. A number in a step `env:`, `with:` or an expression result is a string there and works on GitHub.
""" + rep('na-min-matrixinf') + "A GitHub run of it takes about 45 minutes.\n" + V + "5b2d0a9 runs the `.inf`, `.nan` and `1e400` legs green too (`na-inf`), so this is not a regression."},
{'key': 'na4', 'fx': 'na-min-litexpr', 'title': "(main only for `working-directory`) (low) Blanks around a literal `working-directory:` or `shell:` of a composite action step, and around `working-directory: ${{ ' app ' }}` in a workflow, are trimmed; GitHub fails the step (false green)", 'label': 'bug', 'body':
y('na-min-litexpr', W, '.github/actions/c/action.yml') + "**Expected (GitHub):** " + B + """51280740394: `act_wd=failure`, `act_plain=failure`, `act_shell=failure`, `wf_wd=failure`; only the plain literal of a workflow step is trimmed (`wf_plain=success`).

**Actual (lci):** all five are `success`.

**Likely cause:** `internal/runner/step.go:workingDirShown` trims each value without `${{` (the fix of #332). That is right for a literal in a workflow file. It is not right in a composite action (`lr.frame != nil`), and not for an expression of one string literal, which the loader has already folded into its text (`foldLiterals`), so the `${{` is gone. `shell:` goes through `internal/shell/command.go:Resolve`, which trims; `ResolveValue` (#455) knows the rule for expressions only.
""" + rep('na-min-litexpr') + V + "5b2d0a9 fails the three `working-directory` steps as GitHub does (it also failed `wf_plain`, #332), so that part is main only. `act_shell` is `success` there too."},
]
I[2]['body'] = I[2]['body'].replace('@MINI@', os.environ.get('MINIRUN', 'do nothing: at the last check, about 4 minutes later, they were still "in progress" (a normal leg takes 3 seconds; the same legs of `na-inf` hung for at least 17 minutes). In the two older runs named below, which have ended, such a leg is `failure` after 45 minutes, without a log, with the annotation'))
json.dump(I, open(R + '/findings/issues-na.json', 'w'), indent=1, ensure_ascii=False)
C = {917: "The same cause also changes the order of `.*`, not only of `toJSON`. lci main e0abca6, Linux. Fixture `na-min-keyorder`, run " + B + """51280551035:

| expression | GitHub | lci |
|---|---|---|
| `join(fromJSON(env.SVC)[0].*, ' ')` | `web web:7 arm64` | `arm64 web:7 web` |
| `join(case(true, fromJSON(env.REL).tag, ..).*, '.')` | `2.10.3` | `3.2.10` |
| `join((fromJSON(env.REL))['tag'].*, '.')` | `2.10.3` | `3.2.10` |
| `join((fromJSON(env.REL)).tag.*, '.')` | `2.10.3` | `3.2.10` |
| `join((env.REL && fromJSON(env.REL)).tag.*, '.')` | `2.10.3` | `3.2.10` |
| `join(fromJSON(env.REL).tag.*, '.')`, `join(fromJSON(env.REL)['tag'][*], '.')` | `2.10.3` | `2.10.3` |

`REL` is `{"tag":{"major":2,"minor":10,"fix":3}}`: a version string from its parts gets another order. Rows 3 to 5 are not an index or `case()`: `orderedJSON` in `internal/expr/rewrite.go` follows a path only when it comes directly after `fromJSON(...)`, not after parentheses.
""",
406: "Still open on main e0abca6 (Linux) for a `-0` that `&&` or `||` returns (see the comment with `su-min-neg0`). Fixture `na-min-keyorder`, run " + B + """51280551035: `${{ github.ref && -0 }}` and `format('{0}', false || -0)` are `-0` on GitHub and `0` in lci, `toJSON(-0 && 1)` is `-0` on GitHub and `0` in lci. `toJSON(-0)` and `toJSON(-0 || 0)` agree. In `na-types` (""" + B + """51280219369 and the other runs of that push) a `working-directory: ${{ github.ref && -0 }}` therefore fails on GitHub (no folder `-0`) and runs in `0` in lci.
""",
81: "More `fromJSON` text that GitHub's runner accepts and lci main e0abca6 refuses (Linux, step `env:`). Fixture `na-json`: 1,800 random JSON-like texts, one step each, run " + B + """51278420940. 1,780 agree (387 values that are equal, 1,393 errors on both sides). The other 20 are accepted by GitHub only; besides the forms of `pi-json2` (`new Date(1)`, a text that starts with a comma) these are new:

| text | GitHub | lci |
|---|---|---|
| `{"a": ,}`, `{99: ,}`, `{NaN:\\u00a0,}` (no value before the comma) | `{"a": ""}` | step fails |
| `{0://c`, line break, `,"z":1}` (only a comment as the value) | `{"0": "", "z": 1}` | step fails |
| `[{"a":[,2]}]` (no first item) | `[{"a": ["", 2]}]` | step fails |

The first one is what a shell script writes when a variable is empty (`{"count": $N, "ok": true}`): GitHub continues with an empty string, lci stops the step.
"""}
for n, t in C.items(): open(R + '/findings/na_c%d.md' % n, 'w').write(t)
H = """# NA: expression results in bulk with a local oracle, lci main e0abca6

Linux only (Ubuntu 24.04 host). The oracle is npm `@actions/expressions` 0.3.62, changed to the rules of the runner; it is only a filter: each difference below is measured on GitHub.
Tools in `findings/na_fuzz/`: `gen.py` (seeded typed generator), `syn.py` (operator chains, blanks, line breaks), `oracle.mjs` + `naeval.go.txt` (evaluators: the package in a folder of its own, and a small `cmd/` program in a copy of lci),
`cmp.py` (compare), `meta.py` (the same value through `hashFiles`, `&&`, `||`, `case()`), `wf.py`/`wfs.py` (fixtures: runner places, server places), `agg.py` (numbers, characters), `jtext.py` (JSON-like texts), `valtypes.py` (values of each type in each step field), `places.py` (contexts as input), `res.py`/`vdiff.py`/`jres.py` (compare a GitHub run with lci), `write.py` (writes this file).

"""
for n, x in enumerate(I, 1): H += '## %d. %s\n\n- Key %s, fixture `%s`. OS: linux.\n- Duplicate check: %s\n\n%s\n\n' % (n, x['title'], x['key'], x['fx'], {
 'na1': 'none found. #214 (parentheses around a filter) and #805 (properties and indexes of arrays) are other forms of the same function; all closed.',
 'na2': '#213 (closed) is the same function `skipEval`, for compares and `toJSON`; the filter, index, join, key case and key order forms are not in it and still fail.',
 'na3': 'none found ("infinity", ".inf", "nan", "1e400" with "matrix"). #822 is about `fromJSON` on the server, #592 about literals that GitHub refuses.',
 'na4': '#332 (closed) asked for the trim in workflow files; #455 (closed) is the evaluated `shell:`. Neither looks at composite actions or folded literals.'}[x['key']], x['body'])
H += open(R + '/findings/na_fuzz/tail.md.txt').read()
open(R + '/findings/na.md', 'w').write(H)
