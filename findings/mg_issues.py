"""Writes findings/issues-mg.json and findings/mg_c*.md."""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def wf(fx, name='w.yml'):
    return open(os.path.join(H, '..', 'fixtures', fx, '.github', 'workflows', name)).read().rstrip()
def repro(fx, args=''):
    return f"""**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json --os-policy strict --no-cache{args}
```
"""
V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
OUT = []
def add(key, fx, title, body, args='', ver='5b2d0a9 behaves the same, so this is not "(main only)".'):
    OUT.append(dict(key=key, fx=fx, title=title, body=body.strip() + '\n\n' + repro(fx, args) + '\n' + V + ver + '\n', label='bug'))

add('mg12', 'mg-min-shaver',
 'An action pinned by commit SHA gets the rules of the newest major in every shim: `upload-artifact@<v4.3.6>` drops hidden files, `download-artifact@<v4.1.8>` flattens one match, `setup-node@<v4>` wants a lockfile, `setup-java@<v4>` refuses `adopt` (false red)',
f"""ADR 0042 and ADR 0159 say "a ref that is not a version tag (a commit SHA, a branch) is the newest version". For a branch that is right. For a SHA it is an assumption, and GitHub runs the code of the pinned commit. Pinning by SHA with a `# v4.x.y` comment is what Dependabot, Renovate and the security guides write, so this touches many repositories. Minimal workflow (fixture `mg-min-shaver`; `package.json` has `"packageManager": "npm@10.9.2"` and there is no lockfile):

```yaml
{wf('mg-min-shaver')}
```

**Expected (GitHub):** {R}51475714844: all five jobs succeed.

**Actual (lci):** `hidden`, `pattern`, `node` and `java` fail, exit 1. With the tag of the comment in place of the SHA (`@v4.3.6`, `@v4.1.8`, `@v4.4.0`, `@v4.7.1`) all five pass in lci, so the shims know the old rules and only the version is lost. `remote_actions: true` changes nothing.

| pin | GitHub ({R}51475509144, `mg-l`) | lci |
|---|---|---|
| upload-artifact v4.3.6, `path: dist` with `dist/.well-known/` | hidden files are in the artifact | left out |
| download-artifact v4.1.8, `pattern:` with one match | `all/site-linux/index.html` | `all/index.html` |
| setup-node v4.4.0, `packageManager: npm@...`, no lockfile | success | fails: "Dependencies lock file is not found" |
| setup-java v4.7.1, `distribution: adopt` | success | fails |
| setup-go v5.5.0, `go env GOTOOLCHAIN` after the step | `auto` | `local` (`@v5.5.0` gives `auto`) |
| checkout v4.1.7 `outputs.commit`, upload-artifact v4.3.6 and v4.4.0 `outputs.artifact-digest` | empty (no such output) | set |

A wrong green is possible the other way round: a script that relies on the flat download or on the missing hidden files.

**Likely cause:** `internal/shims/artifact_shims.go:actionMajor` returns 0 for a SHA, and each version test reads 0 as "newest" (`actionAtLeast`, `actionBefore`, `actionBeforePatch`, `nodeAutoCache`, `javaKnown`, `RequestEnv`). Ways to know the version: the `# vX.Y.Z` comment after the `uses:` value, the tags of the action (`git ls-remote --tags`, which the ref check of ADR 0116 can ask in the same call), or a table of the released commits. The check for refused versions (fixture `mg-min-shapin`) needs the same information. If the version stays unknown, a note or a `version:` gap would tell the user.
""")

add('mg1', 'mg-min-shapin',
 'A deprecated `actions/cache` or artifact action pinned by commit SHA (or a tag such as `v3-node20`) runs green in lci; GitHub fails the job in "Set up job"',
f"""ADR 0116 says "A branch or a commit of a refused version still runs the shim", and #320 (closed) checks only tags of the form `vN[.N[.N]]`. GitHub checks the commit too. Pinning actions by SHA is common, so an old pin is the likely case. Minimal workflow (fixture `mg-min-shapin`):

```yaml
{wf('mg-min-shapin')}
```

**Expected (GitHub):** {R}51472080217: all three jobs fail before the first step, for example "This request has been automatically failed because it uses a deprecated version of `actions/cache: 88522ab9f39a2ea568f7027eddc7d8d8bc9d59c8`".

**Actual (lci):** the shim runs, all jobs `success`, exit 0, no gap.

More refs, measured in {R}51471086981 (`mg-c`) and {R}51473043573 (`mg-i`):

| ref | GitHub | lci |
|---|---|---|
| commit of cache v3.3.1, v4.0.0, v4.1.2; `cache/save@<commit of v3.3.1>` | refused | runs |
| commit of upload-artifact v3.1.3, download-artifact v3.0.2 | refused | runs |
| `upload-artifact@v3-node20`, `@v2-preview`, `@1.0.0`; `download-artifact@v3-node20`, `@v3.1.0-node20` | refused | runs |
| `cache@v3`, `@v3.4.0`, `@v4.2.0`, `@releases/v1`; `upload-artifact@v4.0.0`, `@v4-beta`, `@main`, `@releases/v1`; the commit of upload-artifact `v3.2.2-node20` | not refused | runs |

**Likely cause:** `internal/planner/steps.go:deprecatedRef` returns "" when `tagVersion(ref)` does not parse. A fix needs the commits of the refused tags (a fixed list, the tags no longer move) and the tags with a suffix or without `v`.
""")

add('mg2', 'mg-min-depif',
 'A deprecated action version (`actions/cache@v2`, `upload-artifact@v3`) on a step that its `if:` skips leaves no gap in lci, also in a composite action; GitHub fails the job in "Set up job" or at the composite step',
f"""Rest of #320 and #150. Minimal workflow (fixture `mg-min-depif`):

```yaml
{wf('mg-min-depif')}
# acts/opt/action.yml (composite, input upload: default 'false')
#   - {{shell: bash, run: echo x > o}}
#   - {{if: "inputs.upload == 'true'", uses: actions/upload-artifact@v3, with: {{name: mg-opt, path: o}}}}
```

**Expected (GitHub):** {R}51473389016: both jobs fail with "This request has been automatically failed because it uses a deprecated version of ..."; `DIFF::step_if=ran` and `DIFF::composite_if=ran` are never printed.

**Actual (lci):** both jobs `success`, exit 0, `gaps: []`: nothing tells that the job cannot run on GitHub. Without the `if:` lci has at least the gap `action:actions/cache` with `unsupported:invalid-step`.

ADR 0141 says that GitHub resolves "also the action of a step that its `if:` skips" and fails the leg there; the rule is not applied to a refused version.

**Likely cause:** `internal/planner/steps.go`: `classify` sets `unsupported:invalid-step` for `deprecatedRef` without `SetupError`/`Unresolved` (unlike `checkShimRef`), and the caller then sets `skip:if-false` when `IfResult == IfFalse`. In a composite action the nested step is classified only when it runs. With `SetupError` set the leg would fail as on GitHub, also without the `if:` (a job with `uses: ./acts/pack` and an unconditional `upload-artifact@v3` fails on GitHub, {R}51473389068, and is green with a gap in lci).
""")

add('mg3', 'mg-min-mask',
 'Built-in masks are out of date: GitHub masks `ghs_` tokens of the new format (`_`, `-`, dots, any length) and JWTs whose header starts with `typ`, `kid` or `x5t`; lci prints them and passes them as job outputs',
f"""The patterns of #515, #650 and ADR 0130 no longer match what GitHub does. Minimal workflow (fixture `mg-min-mask`, dummy values):

```yaml
{wf('mg-min-mask')}
```

**Expected (GitHub):** {R}51472498245: both values print as `***`, both job outputs are dropped because they may hold a secret, `DIFF::len=0 0`, and `deploy` fails.

**Actual (lci):** both values are printed in clear text in the local log, the outputs reach the next job (`DIFF::len=47 44`) and the run is green.

| what | GitHub (measured) | lci |
|---|---|---|
| `ghs_` | `ghs_` and 36 or more of `[A-Za-z0-9._-]`, also inside a longer word (`xghs_...`) | exactly 36 letters or digits, whole word |
| JWT | a word that starts `eyJhbGciOi` (`alg`), `eyJ0eXAiOi` (`typ`), `eyJraWQiOi` (`kid`) or `eyJ4NXQiOi` (`x5t`) and at least one more character, up to a blank, a quote or `;`; no payload or signature needed | only `eyJhbGciOi....eyJ....` |

Not masked on GitHub: headers that start with `enc`, `cty`, `x5c`, `jku` or `iss`. The other patterns (`ghp_`, `gho_`, `ghu_`, `ghr_`, `npm_`, `v1.`, `Bearer`, URL, `pwd=`) still match. Probes: {R}51471077782, {R}51472064633, {R}51472490439.

**Likely cause:** `internal/runner/output.go:maskPatterns` (the `ghs_` and `eyJhbGciOi` entries and their hints).
""")

add('mg4', 'mg-min-concobj',
 '`concurrency: ${{ fromJSON(...) }}` with an object works on GitHub (group, cancel-in-progress, queue); lci ignores the group, and fails the job when the object has `queue`',
f"""ADR 0113 says of this form "no GitHub run tested it". Minimal workflow (fixture `mg-min-concobj`, `obj.yml`; `b` and `c` are the same as `a`):

```yaml
on: push
jobs:
  a: &j
    concurrency: ${{{{ fromJSON(format('{{{{"group":"mg-obj-{{0}}","cancel-in-progress":false}}}}', github.run_id)) }}}}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps: [{{run: sleep 30}}]
  b: *j
  c: *j
```

| object | GitHub | lci e0abca6 | 5b2d0a9 |
|---|---|---|---|
| `group` and `cancel-in-progress: false`, 3 jobs ({R}51472843391) | one at a time, the pending job is cancelled | all three run at once, gap `unsupported:concurrency-expression` | as GitHub |
| `group` and `queue: max` ({R}51472843339) | the three jobs run one after the other, success | all three fail: "Unexpected value 'queue'" (false red) | one is cancelled |
| `cancel-in-progress` is the string `"true"` ({R}51472843289) | the job fails | runs, gap | runs |

Also measured on GitHub: `cancel-in-progress: true` cancels the running job ({R}51471074479), the workflow level works ({R}51471074647), a number as group works ({R}51472080095), an object without `group` ({R}51472079478), with `Group` ({R}51472079492) or with another key ({R}51472079936) fails.

**Likely cause:** `internal/runner/concurrency.go:groupName`: `errGroupObject` for an object with only known keys, and `queue` is missing in the list of known keys. The object needs the reader that a `concurrency:` mapping has. `queue: max` itself is #985.
""", ' --parallel 6', 'The first row is (main only): 5b2d0a9 honours the group. The other two rows differ in 5b2d0a9 too.')

add('mg5', 'mg-min-concblank',
 '(low) Concurrency group from an expression: lci trims blanks (`\'x \'` and `\'x\'` become one group, so a job is cancelled) and drops a group of only blanks; GitHub keeps both',
f"""Minimal workflow (fixture `mg-min-concblank`, `trail.yml`):

```yaml
on: push
jobs:
  a: {{concurrency: "${{{{ format('mg-bl-{{0}}', github.run_id) }}}}", runs-on: ubuntu-latest, steps: [{{run: sleep 30}}]}}
  b: {{concurrency: "${{{{ format('mg-bl-{{0}} ', github.run_id) }}}}", runs-on: ubuntu-latest, steps: [{{run: sleep 20}}]}}
  c: {{concurrency: "${{{{ format(' mg-bl-{{0}}', github.run_id) }}}}", runs-on: ubuntu-latest, steps: [{{run: sleep 20}}]}}
```

| case | GitHub | lci |
|---|---|---|
| groups `x`, `x `, ` x` ({R}51472858797) | three groups, all jobs succeed | one group, `b` is `cancelled:concurrency`, exit 1 (false red) |
| three jobs with `${{{{ github.run_id && ' ' }}}}` (`blank.yml`, {R}51472858874) | one group: a pending job is cancelled | no group, all three run |

The usual source of such a blank is an input or variable with a trailing blank.

**Likely cause:** `internal/runner/concurrency.go:groupName`, `group := strings.TrimSpace(expr.ToString(v))`; the empty result is then "no group".
""", ' --parallel 6')

add('mg6', 'mg-min-conclen',
 '(low) A literal `concurrency` group over 400 bytes: GitHub refuses the whole workflow file; lci runs it',
f"""ADR 0113 checks the length only for a group that an expression made. Minimal workflow (fixture `mg-min-conclen`):

```yaml
on: push
jobs:
  a:
    concurrency: "release-xxx..."   # 401 or more characters, no expression
    runs-on: ubuntu-latest
    steps: [{{run: 'echo "DIFF::a=ran"'}}]
```

**Expected (GitHub):** {R}51472850928: failure without any job (the file is refused).

**Actual (lci):** `success`, exit 0, no gap.

Limits measured on GitHub: 400 characters run ({R}51472079495), 401 do not ({R}51472072236); bytes count: 200 `é` run ({R}51472079388), 201 do not ({R}51472073690). The same at workflow level ({R}51472079446 runs, {R}51472075330 does not) and for a job with `if: false` ({R}51472077324, refused).

**Likely cause:** `internal/runner/concurrency.go:groupName` tests `expr.Contains(raw) && n > maxGroupLen`; the literal case belongs in the loader (`internal/workflow/load.go`), as an invalid workflow file.
""")

add('mg7', 'mg-min-callname',
 '(low) Fail-fast annotation in a called workflow: GitHub writes `"it.test.fail" failed`, lci writes `"it/test.fail"`',
f"""ADR 0168 says "no GitHub run showed the text there". Minimal workflow (fixture `mg-min-callname`):

```yaml
# lib.yml
{wf('mg-min-callname', 'lib.yml')}
---
# w.yml
on: push
jobs:
  it:
    uses: ./.github/workflows/lib.yml
```

**Expected (GitHub):** {R}51472866773, annotation of the cancelled leg: `The strategy configuration was canceled because "it.test.fail" failed`. With a call inside a call it is `"top.middle.inner.fail"` ({R}51472079455).

**Actual (lci):** `The strategy configuration was canceled because "it/test.fail" failed`.

**Likely cause:** `internal/runner/runner.go:legFinished` uses `jb.pj.ID`, which has `/` between the caller and the called job; GitHub's reference name has `.`.
""", ' --parallel 6', '5b2d0a9 writes no such annotation at all (ADR 0168 is newer).')

add('mg8', 'mg-min-callname',
 '(main only) (low) The `name:` of a job that calls a reusable workflow is cut to 100 characters in lci; GitHub keeps it whole',
f"""Minimal workflow (fixture `mg-min-callname`, `w.yml`):

```yaml
on: push
jobs:
  it:
    name: Integration tests of the payment service with the real database and the message broker on the linux runner image   # 112 characters
    uses: ./.github/workflows/lib.yml
```

**Expected (GitHub):** {R}51472866773: the called job is `Integration tests of the payment service with the real database and the message broker on the linux runner image / test (fail)`.

**Actual (lci):** `Integration tests of the payment service with the real database and the message broker on the lin... / test`. (That `(fail)` is missing is #886.)

GitHub does cut the text name of the called job, of a caller with a matrix, and the default name with matrix values; lci is right there ({R}51471074477, {R}51472079624).

**Likely cause:** `internal/planner/matrix.go:calledLegName` calls `legName` for the caller, which applies `cutJobName`; a caller without a matrix must not be cut.
""", ' --parallel 6', '5b2d0a9 keeps the whole name of the caller.')

add('mg9', 'mg-min-actutf',
 '(low) A local `action.yml` in UTF-16 keeps the source text of typed values (`0x10`, `True`, `1.50`), and one in UTF-32 fails the step; GitHub reads both as UTF-8',
f"""Rest of #552 and #516; workflow files were fixed by ADR 0161, action files were not. Minimal fixture `mg-min-actutf`: `acts/u16/action.yml` (UTF-16 LE with BOM) and `acts/u32/action.yml` (UTF-32 LE with BOM), both:

```yaml
name: enc
inputs:
  n: {{default: 0x10}}
  b: {{default: True}}
  f: {{default: 1.50}}
runs:
  using: composite
  steps:
    - shell: bash
      run: echo "DIFF::u16=${{{{ inputs.n }}}} ${{{{ inputs.b }}}} ${{{{ inputs.f }}}}"
```

| file | GitHub ({R}51474093535) | lci |
|---|---|---|
| UTF-16 | `16 true 1.5` | `0x10 True 1.50` |
| UTF-32 | `16 true 1.5` | the step fails |

Big endian is the same ({R}51472837774). PowerShell 5 redirection (`>`) writes UTF-16 LE, so such a file can be made by accident.

**Likely cause:** `internal/workflow/encoding.go:actionText` returns a file with a UTF-16 byte order mark as it is; it should use `unicodeText`, as the workflow reader does.
""")

add('mg10', 'mg-min-hexf',
 '(low) Hex floats with `P`, a sign or no digit before the point (`0x1P4`, `-0x1p4`, `0x.8p1`) are numbers in a workflow file on GitHub; lci keeps the text',
f"""ADR 0161 left them as strings: "no run shows GitHub's result for them". Minimal workflow (fixture `mg-min-hexf`):

```yaml
{wf('mg-min-hexf')}
```

**Expected (GitHub):** {R}51474346477. **Actual (lci):**

| value | GitHub | lci |
|---|---|---|
| `0x1P4` | `16` | `0x1P4` |
| `+0x1p4` | `16` | `+0x1p4` |
| `-0x1p4` | `-16` | `-0x1p4` |
| `0x.8p1` | `1` | `0x.8p1` |
| `0x1p4`, `0x1.8p1` | `16`, `3` | `16`, `3` |

`0X1p4` is `16` too ({R}51474097147). `0x1p`, `0x1.8`, `0x1p1_0`, `0x1p4.0`, `.0x1p4` stay strings on both ({R}51474097668 and the other runs of `mg-j`).

**Likely cause:** `internal/workflow/scalar.go:hexFloatRE`; `^[-+]?0[xX]([0-9a-fA-F]+(\\.[0-9a-fA-F]*)?|\\.[0-9a-fA-F]+)[pP][-+]?[0-9]+$` fits all runs. (`action.yml` keeps the text on both sides: no change there.)
""", ver='5b2d0a9 keeps the text of all hex floats (#606).')

OUT.append(dict(key='mg11', fx='mg-min-callname', label='documentation', title='Docs: three sentences in README and agents.md that lci does not follow (container paths, "same tree" cache, node major)', body="""Found by trying the claims literally.

| text | what lci e0abca6 does |
|---|---|
| README, "Docker only on Linux": the workspace, temp and tool cache are mounted "at their host paths, not `/__w/...`" (also ADR 0081) | a job container sees `/__w/<repo>/<repo>`, `/__w/_temp`, `/__t` and `HOME=/github/home`, as on GitHub (ADR 0087) |
| README step 3 and docs/agents.md step 3: "Legs that passed on the same tree come from the cache" | a new commit with the same tree (`git commit --allow-empty`) runs every leg again. README "Task cache" has it right: "The leg cache reuses a pass only at the same commit" |
| README, "Skipped actions": "a node action uses the node major of `runs.using`" | an action with `using: node20` runs on node 24, as on GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51471077844, ADR 0181) |

**Repro** (in any small repository with a passing workflow)

```sh
lci run --json                                   # success
git commit --allow-empty -m same-tree
lci run --json                                   # runs again, no reason success:cached
```

**Versions:** docs of lci main e0abca6, Linux (Ubuntu 24.04).
"""))
json.dump(OUT, open(os.path.join(H, 'issues-mg.json'), 'w'), indent=1, ensure_ascii=False)

C = {
662: f"""`actions/checkout@v5` is now measured (ADR 0175 says "its behaviour is not known"): with a no-break space before a commit SHA in `ref:`, `@v5` and `@v5.1.0` fail on GitHub, `@v5.0.0` and `@v5.0.1` check the commit out ({R}51471087090, fixture `mg-c`, `c02-nbsp.yml`). lci e0abca6 passes `@v5` and `@v5.1.0` (false green).

In `internal/shims/checkout.go:nbspSHARef` the condition can become `m >= 6 || (m == 5 && actionAtLeast(c.Uses, 5, 1)) || (m == 4 && actionAtLeast(c.Uses, 4, 4))`, with `@v5` read as the newest v5.
""",
944: f"""One more case for the table: a cancel by fail-fast. A leg starts a background loop, another leg of the matrix fails, and an `if: always()` step looks for the loop: on GitHub it is alive ({R}51471074573, fixture `mg-a`, `a13-bg.yml`, `bg=alive`), in lci e0abca6 it is gone (`bg=dead`). A process started with `setsid` lives on both. This also settles the sentence "Not tested on GitHub: a job cancel ..." of ADR 0178: the rule is the same as for a step timeout.
""",
915: f"""The rest of the `toJSON` characters in a call's `with:` (ADR 0183: "not measured"), run {R}51471077727 (fixture `mg-b`): GitHub writes U+0085 and U+007F raw and U+2028 as `\\u2028`. lci e0abca6 writes `\\u0085` for the first and agrees on the other two.
""",
914: f"""The string functions in `workflow_call` `outputs:` follow the server rules too, run {R}51471077727 (fixture `mg-b`): `contains('Σ', 'ς')` is false and `'ẞ' == 'ß'` is true on GitHub; lci e0abca6 gives `true` and `false`, the runner's results (`startsWith('ς', 'Σ')` is true on both). So the whole evaluation context has to change, not only `fromJSON`, `toJSON` and the number rules.
""",
}
for n, t in C.items():
    open(os.path.join(H, f'mg_c{n}.md'), 'w').write(t)
