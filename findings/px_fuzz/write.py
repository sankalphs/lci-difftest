"""Writes findings/px.md and findings/issues-px.json."""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
VER = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
def repro(*fx):
    a = fx[0]
    return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {' '.join(fx)}   # pushes fx/<fixture>, runs lci, compares
# or by hand
git clone -q -b fx/{a} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{a}
lci run --json --os-policy strict --no-cache
```

'''
I = []
def add(key, fx, title, body, old, dup):
    I.append(dict(key=key, fx=fx, title=title, body=body.strip() + '\n\n' + repro(fx) + VER + old, label='bug', dup=dup))

add('px1', 'px-min-callquoted', "Reusable call: a quoted `'true'` or `'5'` for a boolean or number input (in `with:` or as the input's `default:`) runs green in lci; GitHub refuses the workflow (startup failure)", f'''
```yaml
# .github/workflows/bool.yml; callee.yml has the inputs deploy (boolean) and count (number)
on: push
jobs:
  call:
    uses: ./.github/workflows/callee.yml
    with:
      deploy: 'true'
  unit:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::unit=ran"
```

**Expected (GitHub):** the run is a `startup_failure` with no jobs, so `unit` does not run either:

| Value | GitHub run |
|---|---|
| `deploy: 'true'` (boolean) | {U}51272721742 |
| `deploy: 'False'` (boolean) | {U}51272721764 |
| `count: '5'` (number) | {U}51272721620 |
| `deploy: true` (control) | {U}51272721684, success |
| callee: `{{type: boolean, default: 'true'}}`, called without `with:` | {U}51274190136 |
| callee: `{{type: number, default: '5'}}`, called without `with:` | {U}51274190079 |

The strings `' 1 '`, `'+1'`, `'1_000'`, `'inf'`, `'NaN'` and `'0x1p-2'` for a number input are refused in the same way (fixture `px-load2`, w11-w16, for example {U}51272059892). lci takes all of them.

**Actual (lci):** exit 0, `call / c` runs with `deploy=true` and `count=5` (false green). The two `default:` cases also run (fixture `px-load3`).

#70 fixed the expression form (`${{{{ 'true' }}}}`) and #183 the run-time form. The plain quoted scalar still passes.

**Likely cause:** `internal/workflow/call.go:literalFits` gets only the text of the value. It accepts any text that `strings.EqualFold` or `strconv.ParseFloat` can read, and does not know that the YAML scalar was quoted. The check of a declared `default:` (`internal/workflow/load.go`) uses the same function.
''', '5b2d0a9 gives the same result, so this is not "(main only)".', '#70, #183 (closed, other forms), #695 (string inputs), #158 (declaration errors that wait for the call)')

add('px2', 'px-min-plantime', 'A needs cycle, an unknown `needs`, a bad matrix or a `run-name`/`runs-on` expression error in one workflow file stops the whole `lci run` (exit 2); GitHub fails only that file and runs the others', f'''
```yaml
# deploy.yml                          # ok.yml
on: push                              on: push
jobs:                                 jobs:
  build:                                test:
    needs: publish                        runs-on: ubuntu-latest
    ...                                   steps:
  publish:                                  - run: echo "DIFF::test=ran"; exit 1
    needs: build
    ...
```

**Expected (GitHub):** `deploy.yml` fails with no jobs ({U}51273197085). `ok.yml` runs, and its job `test` fails ({U}51273199216).

**Actual (lci):** `lci run --json` exits 2 with `config.needs_cycle` and no job of any file runs. The failing test in `ok.yml` is not reported.

#49 (ADR 0135) made an invalid file fail alone. These errors are found later, in the planner, and still stop everything. Each row was run in lci beside `ok.yml`: exit 2, `ok.yml` does not run. On GitHub the other files of the same push ran.

| File | lci | GitHub run of the bad file |
|---|---|---|
| `needs: nope` | `config.workflow_invalid` | {U}51272042384, no jobs |
| `exclude: [{{b: 1}}]`, `b` is no matrix key | `config.expression_invalid` | {U}51271388910, no jobs |
| `matrix: {{}}` | `config.expression_invalid` | {U}51272048307, no jobs |
| `matrix: {{a: []}}` | `config.expression_invalid` | {U}51272036964, no jobs |
| `include: [{{}}]` | `config.expression_invalid` | {U}51272050065, no jobs |
| `exclude: [{{}}]` | `config.expression_invalid` | {U}51272053414, no jobs |
| `run-name: ${{{{ fromJSON('x') }}}}` | `config.workflow_invalid` | {U}51272060139, no jobs |
| `runs-on: ${{{{ github.nope }}}}` | `config.expression_invalid` | {U}51272060323, no jobs |
| `runs-on: ${{{{ fromJSON('x') }}}}` | `config.expression_invalid` | {U}51272060265, another job of the same file runs |
| `defaults.run.shell: ${{{{ fromJSON('x') }}}}` | `config.workflow_invalid` | {U}51272060100, the job starts and fails |

#692 and #847 (closed) are the same effect for two single expression errors.

**Likely cause:** `internal/planner/plan.go:Build` returns the first error of `topoOrder` (`internal/planner/dag.go`) and of `b.workflow` (`runName`, matrix, `runs-on`) for all workflows. The split into valid and invalid files happens before that, in `workflow.LoadAll`.
''', '5b2d0a9 also stops the run, so this is not "(main only)".', '#49 (its comment names the unknown `needs` case on an older main), #298, #639, #692, #847: all closed')

add('px3', 'px-min-insert', 'The `${{ insert }}` key is not supported: in `env:`, `with:` and matrix `include` lci fails the step or loses the values; as a key of `matrix:` it fails the job; GitHub merges the mapping in', f'''
```yaml
on: push
jobs:
  env:
    runs-on: ubuntu-latest
    steps:
      - env:
          A: a0
          ${{{{ insert }}}}: ${{{{ fromJSON('{{"B":"b1"}}') }}}}
        run: echo "DIFF::env=$A-$B"
```

**Expected (GitHub)**, {U}51273763952 and {U}51273763932, and **actual (lci)**:

| Place | GitHub | lci |
|---|---|---|
| step `env:` | success, `a0-b1` | step fails |
| step `with:` (local action) | success, `a:a1 b:b0` | step fails |
| matrix `include` item | success, `1-2` | success, `1-` (the value is lost without a message) |
| `matrix:` key | success, leg `(1, 2)` | job fails (`matrix.yml`) |

Fixture `px-ins` ({U}51273534982, {U}51273534994) shows the same for workflow `env:` (lci: `workflow env ${{{{ insert }}}}: an array or object is not a string; use toJSON`), `with:` of `actions/checkout`, `env:` and `with:` inside a composite action, and container `env:` (lci passes, but the variable is empty).

**Likely cause:** lci's schema check accepts the key (`internal/act/schema/schema.go:checkMapping`), but nothing expands it: `internal/runner/env.go:evalEnv` and `internal/runner/shim.go:withValues` take `${{{{ insert }}}}` as a name and refuse the object value, and the matrix code takes it as a key.
''', '5b2d0a9 fails the same places (the `include` leg runs), so this is not "(main only)".', 'no issue names the directive; #230 is a whole `env:` as one expression')

add('px4', 'px-min-wholemap', 'A whole step `with:` or job `defaults.run:` given as one expression (`with: ${{ matrix.args }}`) makes lci refuse the workflow or the composite action; GitHub runs it (false red)', f'''
```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy: {{matrix: {{include: [{{t: one, args: {{a: x1, b: x2}}}}, {{t: two, args: {{a: y1}}}}]}}}}
    steps:
      - uses: actions/checkout@v5
      - uses: ./act
        with: ${{{{ matrix.args }}}}
```

| File | GitHub | lci |
|---|---|---|
| `with.yml` (above) | {U}51273177704, both legs pass, the inputs are set | file refused: ``cannot unmarshal !!str `${{{{ mat...` into map[string]string`` |
| `defaults.yml` (`defaults: {{run: "${{{{ matrix.run }}}}"}}`) | {U}51273177795, both legs pass | file refused: `... into model.RunDefaults` |
| `composite.yml` (a composite step with `with: ${{{{ fromJSON(inputs.args) }}}}`) | {U}51273177696, `a:z1 b:z2` | the step `./outer` fails |

**Likely cause:** act's model decodes these fields into fixed Go types (`internal/act/model/workflow.go`: step `With map[string]string`, `RunDefaults`), and `workflow.Parse` / `parseAction` have no pass that keeps an expression, as there is for a whole `strategy:` (#573) and `env:` (#230).
''', '5b2d0a9 gives the same errors, so this is not "(main only)".', '#573 (whole `strategy:`) and #230 (whole `env:`), both closed; the container and services forms (fixtures `pu-min-svcexpr`, `pt-ctr2`) belong to other testers')

add('px5', 'px-min-actdesc', "(main only) Expressions in the parts of a local action.yml that the runner ignores (input `description:`/`required:`, `author:`, `branding:`) are not checked: `description: ... ${{ github.token }}` runs in lci; GitHub cannot load the action", f'''
```yaml
# desc/action.yml
name: d
inputs:
  token:
    description: Token to use, normally ${{{{ github.token }}}}
    default: x
runs:
  using: composite
  steps:
    - run: echo "DIFF::x=ran"
      shell: bash
```

**Expected (GitHub):** {U}51273183597. The step `./desc` fails before the first inner step:

```
Error: .../desc/action.yml (Line: 4, Col: 18): Unrecognized named-value: 'github'. Located at position 1 within expression: github.token
Error: Failed to load .../desc/action.yml
```

The jobs with `required: ${{{{ inputs.other == '' }}}}` and `author: ${{{{ github.actor }}}}` fail in the same way. The control (`default: ${{{{ github.token }}}}`) passes.

**Actual (lci):** exit 0, all four jobs pass and no gap is reported (false green).

These parts allow no expression at all, except a single string literal. A mass check (fixtures `px-act1` and `px-act2`, 550 mutated action.yml files, {U}51270943072 and {U}51272403085) shows the same for syntax errors, an unclosed `${{{{`, `${{{{ insert }}}}`, expression keys, and a key repeated as `${{{{ 'icon' }}}}`, also in `branding.icon`, `branding.color` and `deprecationMessage`.

**Likely cause:** `internal/workflow/action.go`: `inputDefaults` keeps only `default` of each input, and `dropLooseKeys` removes `author` and `branding`, both before the schema check. So nothing reads the expressions there.
''', '5b2d0a9 fails the three steps, as GitHub does.', '#507, #586, #780 (closed; their fixes drop these keys), #779, #404')

add('px6', 'px-min-actstep', 'A composite action step without `run:` or `uses:` (also `{}`) is skipped as a gap (`unsupported:invalid-step`) and the action passes; GitHub cannot load the action', f'''
```yaml
# norun/action.yml: the run: line is missing
name: n
runs:
  using: composite
  steps:
    - name: Test
      shell: bash
    - run: echo "DIFF::x=ran"
      shell: bash
```

**Expected (GitHub):** {U}51273190487. The step `./norun` fails with `(Line: 5, Col: 7): Required property is missing: run` and `Failed to load .../norun/action.yml`. No inner step runs and the next job step is skipped. With `- {{}}` as a step (`empty`): "There's not enough info to determine what you meant".

**Actual (lci):** exit 0. The bad step is skipped, the other inner steps run, and both jobs pass. `gaps` has `unsupported:invalid-step`, but the file is not unsupported, it is broken: a job step without `run:` or `uses:` is refused in a workflow file.

**Likely cause:** `internal/planner/steps.go` gives the step the kind `invalid` with the status unsupported. The schema check of a local action (`internal/workflow/action.go:parseAction`) does not ask for `run` or `uses`.
''', '5b2d0a9 gives the same result, so this is not "(main only)".', '#585 (null `uses`), pi and pc issues about repository and nested actions (other loaders)')

add('px7', 'px-min-litexpr', "(low) Where no expression is allowed, lci accepts any expression that starts with a string literal (`contents: ${{ 'read' || 'write' }}`, `name: CI ${{ '2' }}`); GitHub refuses the file", f'''
```yaml
on: push
permissions:
  contents: ${{{{ 'read' || 'write' }}}}
```

**Expected (GitHub):** the file is refused (failed run with no jobs):

| File | GitHub run |
|---|---|
| `permissions.yml` (above) | {U}51273022284 |
| `name.yml`: `name: CI ${{{{ '2' }}}}` | {U}51273020065 |
| `stepid.yml`: step `id: b${{{{ 'uild' }}}}` | {U}51273017812 |
| `good.yml`: one literal alone, `${{{{ 'read' }}}}` | {U}51273024758, success |

Also refused on GitHub and accepted by lci (fixture `px-load1`, w12-w18): `${{{{ ('read') }}}}`, `re${{{{ 'ad' }}}}`, a step `shell: ${{{{ 'bash' || 'b' }}}}`, workflow `defaults.run.shell` and `working-directory`, and `description:`. A local action.yml has the same fault in `name`, `description`, `runs.pre`, `runs.post`, `pre-if`, `post-if` and a step `id`; there also `${{{{ 'a'.b }}}}` and `${{{{ 'a'[0] }}}}` pass (fixture `px-act1`, {U}51270943072).

**Actual (lci):** exit 0, the jobs pass (false green).

**Likely cause:** `internal/act/schema/schema.go:checkSingleExpression`: with no context it looks only at the first token of the expression (`exprNode.Token().Kind != actionlint.TokenKindString`). It should accept only a value that is one string literal and nothing else.
''', '5b2d0a9 gives the same result, so this is not "(main only)".', '#293 (single literals and numbers), #715 (step `uses:`), both closed')

add('px8', 'px-min-exprkey', '(low) A mapping entry whose key is an expression is not checked: a bad expression in its value, and an expression key in `concurrency:` or `runs-on:`, pass in lci; GitHub refuses the file', f'''
```yaml
# env.yml
on: push
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::test=ran"
  deploy:
    if: github.ref_name == 'main'
    runs-on: ubuntu-latest
    env:
      URL_${{{{ github.ref_name }}}}: ${{{{ secret.DEPLOY_URL }}}}   # typo: secret
    steps:
      - run: ./deploy.sh
```

**Expected (GitHub):** each file is refused (failed run with no jobs):

| File | GitHub run | lci |
|---|---|---|
| `env.yml` (above) | {U}51273984939 | `test` passes, `deploy` is skipped |
| `concurrency.yml`: `concurrency: {{group: g, "${{{{ github.ref_name }}}}": x}}` | {U}51273979714 | passes |
| `runson.yml`: `runs-on: {{labels: ubuntu-latest, "${{{{ github.ref_name }}}}": x}}` | {U}51273986999 | passes |
| `embedded.yml`: env key `x ${{{{ insert }}}}` | {U}51273982073 | the file loads, the job fails |
| `good.yml`: a valid expression key and value | {U}51273989634, success | passes |

The value is also unchecked in `with:` and matrix `include` (fixture `px-load1`, w04-w06: {U}51271357398, {U}51271359769, {U}51271342149).

**Actual (lci):** the files load. Where the bad entry is not evaluated in this run (a skipped job or step), lci is green.

**Likely cause:** `internal/act/schema/schema.go:checkMapping`: after an expression key it does `continue`, so the value is never visited, and a mapping with fixed keys (`concurrency`, `runs-on`) takes any expression key. The `insert` pattern has no anchors, so `x ${{{{ insert }}}}` matches too.
''', '5b2d0a9 gives the same result, so this is not "(main only)".', '#105 (expression keys are evaluated), #848: closed, other points')

add('px9', 'px-min-nullnum', '(low) An empty `strategy.max-parallel:` or `cancel-timeout-minutes:`, and an empty `timeout-minutes:` or `if:` in newer step forms (`parallel:`, `wait-all:`), run in lci; GitHub refuses the file', f'''
```yaml
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    strategy:
      max-parallel:
      matrix: {{a: [1, 2]}}
    steps:
      - run: echo "DIFF::r=${{{{ matrix.a }}}}"
```

| File | GitHub (refused, no jobs) | lci |
|---|---|---|
| `maxpar.yml` (above) | {U}51273015753 | both legs pass |
| `cancelt.yml`: `cancel-timeout-minutes:` with no value | {U}51273010212 | passes |
| `parallel.yml`: a step in `parallel:` with an empty `timeout-minutes:` | {U}51273012060 | passes |
| `waitall.yml`: `- wait-all: true` with an empty `if:` | {U}51273013915 | passes |

**Actual (lci):** exit 0 (false green). `timeout-minutes:` of a job or a normal step is refused in lci since #104, and an empty `fail-fast:` or `continue-on-error:` is refused too.

**Likely cause:** `internal/workflow/load.go:nullTimeout` looks only for the key `timeout-minutes` in the job and step mappings that `jobStepMaps` gives, which has no `parallel:` members. The pass that drops an empty `if:` runs before the check of the keys of a `wait-all:` step.

The opposite case, a false red: `cancel-timeout-minutes: .inf` runs on GitHub ({U}51271391294); lci refuses the file (``cannot unmarshal !!str `Infinity` into float64``). `timeout-minutes: .inf` runs on both.
''', '5b2d0a9 accepts `maxpar.yml` and `cancelt.yml` too, so this is not "(main only)"; it does not know background steps.', '#104, #162, #605: closed, other keys or values')

json.dump([{k: v for k, v in i.items() if k != 'dup'} for i in I], open(D + '/issues-px.json', 'w'), indent=1, ensure_ascii=False)
T = {
 'px-act1': ('308 action.yml files, one step each', '120 differ: px5, px6, px7; #592 class (`1e999`), `-Infinity` (ADR 0024), `<<` (#551 class)'),
 'px-act2': ('242 action.yml files', '80 differ: same causes, px4 (`with: ${{ env }}`)'),
 'px-ins': ('`${{ insert }}` in 8 places', 'px3'),
 'px-load1': ('43 workflow files', '29 differ: px7, px8, px9, px4, known `queue` issue, `-Infinity`; the lci run itself stops at w47 (px2)'),
 'px-load2': ('41 workflow files', '14 differ: px1, px2, px4, unfiled items below'),
 'px-load3': ('quoted input defaults of a called workflow', 'px1'),
}
md = '''# PX: which workflow and action files load, by mass mutation with a local oracle, lci main e0abca6

Linux only (Ubuntu 24.04 host). Expected values are measured on GitHub. A refused file is a run with no jobs.

Method (tools in `findings/px_fuzz/`): the oracle is the npm package `@actions/workflow-parser` 0.3.62, for action.yml its template
reader with the runner's `action_yaml.json`. lci's loader runs in one process (`pxload.go.txt`). `gen.py` puts about 300 values at every
path of 4 workflow and 3 action seeds, and renames, repeats, deletes and adds keys; `families.py` has hand-made families (needs graphs,
ids, step key combinations, calls, YAML forms); `rnd.py` splices subtrees of 3,455 fixture workflows. About 200,000 files were compared
locally, then one file per cluster was asked on GitHub (`wffix.py`, `actfix.py`). The oracle was only a filter: only differences that
GitHub confirmed are listed.

'''
for n, i in enumerate(I, 1):
    md += f"## {n}. {i['title']}\n\n- Key {i['key']}. OS: linux.\n- Duplicate check (`dd.py`, issues #859-#989): {i['dup']}.\n\n{i['body']}\n\n"
md += f'''## Not filed (low or artificial)

- A string literal that contains `${{{{` (`env: ${{{{ '${{{{ a }}}}' }}}}`, also `matrix`, `fail-fast`, `continue-on-error`): GitHub refuses the file (px-load1
  w23-w26, for example {U}51271378971), lci loads it. `internal/workflow/load.go:foldLiterals` leaves such literals out on purpose.
- `-Infinity` in an expression is refused by lci and runs on GitHub ({U}51271391457). ADR 0024 documents it.
- `timezone: Local` in a schedule loads on GitHub ({U}51272060062); lci refuses it.
- `on.image_version.names: {{a: b}}` is refused by GitHub ({U}51272051573) and loads in lci.
- The same expression key twice in one `env:`: GitHub loads the file and the job fails ({U}51272060032); lci refuses the file.
- `{{~: x}}` inside `author:`, `branding:` or an input `description:` of an action.yml loads on GitHub and is refused by lci.

## What matched

- Needs graphs (names in another case too), ids of 99 to 101 characters, all combinations of up to three of 16 step keys, also in
  `parallel:`, and repeated keys: no new difference.
- On GitHub refused as in lci: a line with only a tab, a tab before a comment, `timezone: utc`, a container without an image.
- The parsed models (jobs, needs, steps, uses, events) are the same for all files that both sides accept. lci counts the members of a
  `parallel:` group as steps, and skips a step with a null `run:` as a gap (px_c108.md).
- Splices of fixture workflows gave only known differences. No panic and no hang of the loader.

## Comments for existing issues

`px_c108.md` (null `run:`), `px_c551.md` (`<<` in ignored parts of action.yml), `px_c592.md` (`1e999` in action.yml).

## Fixtures

| fixture | content | result |
|---|---|---|
'''
for f, (a, b) in T.items(): md += f'| {f} | {a} | {b} |\n'
for i in I: md += f"| {i['fx']} | minimal fixture of {i['key']} | confirmed |\n"
open(D + '/px.md', 'w').write(md)
print(len(I))
