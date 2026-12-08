# VJ: local JavaScript actions (lifecycle, metadata, process)

lci 5b2d0a9 on both hosts (Windows `0.0.0-dev+5b2d0a9`). Source lines are at 5b2d0a9 (`git show 5b2d0a9:<file>`).
Fixtures are plain JS, no npm, no downloads (node 24.22.3 from the lci tool cache).
Prior coverage not repeated: YG (yg.md), YS (ys.md), XL (xl.md), WI (wi.md).
Generator: `findings/vj_gen.py` (`python findings/vj_gen.py <name>`).

## 1. action.yml input `required: 'true'` (quoted), `required: maybe` or a mapping `description:` fails the step in lci; GitHub runs the action (false red)

- OS: both. Severity: medium (false red). The quoted form `required: 'true'` / `"false"` is common in real actions.
  Remote actions (`remote_actions: true`) and composite actions are read by the same `workflow.ReadLocalAction`
  (`internal/runner/action.go:150`, `actionAt`), so they fail the same way (inference from the code; only local
  node actions were run).
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48086038964 (`vj-min-inmeta`); also
  `vj-meta` `meta1.yml` (cases `req_maybe`, `req_str`, `req_map`, `desc_map`).
- Minimal fixture `vj-min-inmeta` (branch `fx/vj-min-inmeta`):

```yaml
# .github/actions/req_str/action.yml
name: x
description: x
inputs:
  a:
    description: d
    required: 'true'       # also: required: maybe, required: {x: 1} (vj-meta)
    default: v
runs: {using: node24, main: index.js}
# .github/actions/desc_map/action.yml: the same with  description: {k: v}  and no required:
# workflow step
      - { id: req_str, continue-on-error: true, uses: ./.github/actions/req_str }
```

- Expected (GitHub, both OSes): the action runs, `INPUT_A` = `v`, outcome `success` for all four cases.
- Actual (lci, Windows and WSL): the step fails before node starts:
  `config.workflow_invalid: .github/actions/req_str/action.yml:4: unmarshal errors: line 4: cannot unmarshal !!str `true` into bool`
  (`req_maybe`: `!!str `maybe` into bool`; `req_map`: `!!map into bool`; `desc_map`: `!!map into string`).
- Steps: `python harness/difftest.py all vj-min-inmeta`.
- Likely cause: the act model decodes the input definition into typed fields:
  `internal/act/model/action.go:124-126` (`Description string`, `Required bool`). Inference (not shown by a run):
  the runner reads only `default` and `deprecationMessage` of an input and ignores the other keys. Fix: decode
  `description`/`required` loosely (or not at all), as XL found for unknown input keys (`in_unk` passes on both).
- Duplicate check: `--search "required input"`, `"description mapping"`, `"action.yml type"` (sankalphs and
  Sathvikar01): none. Close but different: #247 (empty key), #282 (typed keys). New.

## 2. (low) action.yml input `Default:` / `DEFAULT:` (key in another case) is ignored by lci; GitHub uses it

- OS: both. Severity: low.
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48086038964 (`vj-min-inmeta`, cases
  `def_case`, `def_upper`), and `vj-meta` `def_key_case`.

```yaml
inputs:
  a:
    description: d
    Default: v     # or DEFAULT: v
runs: {using: node24, main: index.js}
```

- Expected (GitHub, both OSes): `INPUT_A` = `v`.
- Actual (lci, both hosts): `INPUT_A` = `""` (the input is declared, without default). Step passes.
- Other key case on GitHub (vj-meta meta2): `Runs:` and `runs: {Using:, Main:}` fail the step on GitHub (lci fails too);
  a top-level `Inputs:` is ignored on both (`INPUT_A` unset). So the input `default` key is case-insensitive on GitHub
  (only `Default` and `DEFAULT` were tested; `deprecationMessage` case was not tested).
- Likely cause: `internal/act/model/action.go:126` (`Default string `yaml:"default"``), a case-sensitive yaml tag.
- Duplicate check: `--search "Default case"`: #248 is about `inputs` context key case, a different defect. New.

## 3. (low) A literal-only expression in `runs.main` / `runs.post` (`main: "${{ 'index.js' }}"`): GitHub runs index.js; lci looks for a file named `${{ 'index.js' }}`

- OS: both. Severity: low.
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48086049927 (`vj-min-mainexpr`, cases
  `lit` and `pst`); also `vj-meta` `main_expr`, `post_expr`.

```yaml
runs:
  using: node24
  main: "${{ 'index.js' }}"        # case pst: main: index.js, post: "${{ 'post.js' }}"
```

- Expected (GitHub, both OSes): the template reader folds a literal-only expression into its text, so `main` is
  `index.js` and the step passes; the `post` form runs `post.js`. Any expression that is not one literal fails the
  step on GitHub: `format(...)` gives `A template expression is not allowed in this context`; `inputs.*`, `env.*`,
  `github.*`, `runner.*` give `Unrecognized named-value: '<name>'`. lci fails those too (outcome matches).
- Actual (lci, both hosts): `Error: Cannot find module '<action dir>\${{ 'index.js' }}'`, the main step fails;
  with the `post` form the `Post Run` step fails (`failure:continue-on-error` under `continue-on-error`).
  The GitHub logs of `vj-min-mainexpr` hold `DIFF::pst.ran` 4 times (main + post, 2 legs); the lci log once (main).
- Likely cause: `internal/workflow/action.go:228` copies `runs.main`/`post` as raw text; `runNode` joins it to the
  action dir. lci unwraps literal-only `if:` values (Sathvikar01/lci#550), but not other action.yml strings.
- Duplicate check: `--search "runs.main expression"`: none. Close: #293 (literal expressions in workflow keys), #334
  (main not a file). New, low.

## 4. (low) Post of a local node action: GitHub reads action.yml again when the post runs; lci uses the metadata from the main step

- OS: both. Severity: low (needs an action.yml that changes between main and post), but two forms are a false green.
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48086462617 (`vj-min-postreload`);
  also `vj-change` (cases `rwp`, `gone`, `twice`), https://github.com/sankalphs/lci-difftest/actions/runs/48086020571.
- Minimal fixture `vj-min-postreload` (branch `fx/vj-min-postreload`): each main script edits its own action.yml.

```yaml
# .github/actions/rwp/action.yml   (m.js: replace 'p1.js' with 'p2.js' in this file)
runs: {using: node24, main: m.js, post: p1.js}
# .github/actions/def/action.yml   (m.js: replace 'd1' with 'd2'; p.js prints INPUT_X)
inputs: {x: {description: x, default: d1}}
runs: {using: node24, main: m.js, post: p.js}
# .github/actions/nop/action.yml   (m.js: delete the line '  post: p.js')
runs: {using: node24, main: m.js, post: p.js}
# .github/actions/pif/action.yml   (m.js: replace 'always()' with 'false' in post-if)
# workflow: one job, steps  uses: ./.github/actions/{rwp,pif,def,nop}  (no continue-on-error)
```

- Expected (GitHub, both OSes): the post step loads the manifest again:
  - `rwp`: the new script runs (`DIFF::rwp.post=p2`).
  - `def`: the post sees the new default (`DIFF::def.post=d2`; main saw `d1`).
  - `nop`: `Post Run ./.github/actions/nop` fails with `##[error]Value cannot be null. (Parameter 'target')`; the job is `failure`.
  - action.yml deleted by main (`vj-change` `gone`): the post fails with
    `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '.../gone'` (passes only under `continue-on-error`).
  - `post-if` seems kept from main time: `pif` (main changes `always()` to `false`) runs its post on both sides.
    One case only.
- Actual (lci, both hosts): `rwp.post=p1`, `def.post=d1`, `nop` and `gone` posts run their old script and pass; job
  `success` (GitHub `failure`).
- Steps: `python harness/difftest.py all vj-min-postreload`.
- Likely cause: the post keeps the `*workflow.LocalAction` and script of the main step
  (`internal/runner/action.go:397`, `p.script`, `p.act`; `runPost` uses them at `:639` and `:752`). GitHub's
  post step seems to load the manifest again (inference from the results). Fix: read the local action again in
  `runPost` (keep `post-if` and the step's `with:`), fail the post when it is gone or has no `post`. Main (42337d37)
  is the same: `git diff 5b2d0a9 HEAD -- internal/runner/action.go` adds no `ReadLocalAction` in the post path.
- Duplicate check: `--search "post action.yml"`, `"rewrites action.yml"` (sankalphs and Sathvikar01): none. #192 is the
  remote action cache copy (another path). New.

## 5. (low) Local action classified at plan time: an earlier step that rewrites an unknown-`using` or docker action.yml into a node action does not help; lci fails or skips the step, GitHub runs it

- OS: both. Severity: low (false red / gap).
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48086474505 (`vj-min-planrecheck`);
  also `vj-change` cases `fu`, `fd`, `fdf` (a dir with only a `Dockerfile` that gets an action.yml).

```yaml
# committed: .github/actions/fixu/action.yml  runs: {using: node99, main: index.js}
#            .github/actions/fixd/action.yml  runs: {using: docker, image: Dockerfile}
jobs:
  t:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: |
          sed -i 's/node99/node24/' .github/actions/fixu/action.yml
          printf 'name: x\ndescription: x\nruns:\n  using: node24\n  main: index.js\n' > .github/actions/fixd/action.yml
      - uses: ./.github/actions/fixu
      - uses: ./.github/actions/fixd
```

- Expected (GitHub, both OSes): both actions run as node24 actions (`fu.main=ran`, `fd.main=ran`), job `success`.
- Actual (lci, both hosts): `fixu` fails with `Fail to load ./.github/actions/fixu: runs.using 'node99' is not
  supported`, job `failure`. In `vj-min-planrecheck`, `fixd` is then `skip:previous-failure`, so the docker half is
  shown only by `vj-change` (`continue-on-error` steps): `fixd`/`fixdf` are `skipped` with gaps
  `unsupported:docker-action` (no docker on these hosts), GitHub `success` with `fd.main=ran`/`fdf.main=ran`.
- Steps: `python harness/difftest.py all vj-min-planrecheck`.
- Likely cause: `internal/planner/steps.go:286-318` (`localAction`) classifies at plan time; at run time
  `internal/runner/step.go:74-99` re-reads the action only for `ReasonLocalActionMissing` (`appearedAction`), and
  fails `ReasonLocalActionUnknown` / skips `ReasonDockerAction` from the plan. Same on main (step.go:76-95).
  Fix: call `appearedAction` (re-read) for every local action step, not only missing ones.
- Duplicate check: `--search "plan time unknown using"`, `"docker action rewritten"`, `"runs.using unknown"`: none. New.

## 6. (low) GitHub masks `pwd=<value>` and `password=<value>` in step logs (any case) without a secret; lci prints them

- OS: both. Severity: low (log text only; outside VJ's area, found by chance in `vj-proc`). Run steps and node
  actions are the same.
- Evidence (GitHub): https://github.com/sankalphs/lci-difftest/actions/runs/48087538891 (`vj-min-pwdmask`); first
  seen in `vj-proc` run https://github.com/sankalphs/lci-difftest/actions/runs/48085020730 (`DIFF::pp.***`). The repo
  has no secrets and no variables.

```yaml
      - shell: bash
        run: |
          echo 'DIFF::r0.pwd=unset'       # GitHub log: DIFF::r0.***
          echo 'DIFF::r3.password=abc'    # GitHub log: DIFF::r3.***
          echo 'DIFF::r9.xpwd=abc'        # not masked
```

- Expected (GitHub, both OSes, run step and node action `console.log`): masked (`***` from the key to the end of the
  value): `pwd=unset`, `pwd=abc`, `PWD=abc`, `password=abc`, `Password=abc`. Not masked: `passwd=abc`, `pass=abc`,
  `pwd:abc`, `pwd = abc`, `xpwd=abc`, `secret=abc`, `token=abc`, `apikey=abc`.
- Actual (lci, both hosts): every line is printed as is; lci logs and `result.json` tails show `password=abc`.
- Steps: `python harness/difftest.py all vj-min-pwdmask`.
- Likely cause: the GitHub runner registers built-in regex masks for `pwd=` / `password=` (connection-string style)
  in its secret masker (inference from the results; the end of the masked text, e.g. at `;`, was not tested). lci's
  masker (`internal/runner` masker) masks only registered secrets and `add-mask` values. Not in `git grep password= HEAD -- internal`.
- Duplicate check: `--search "password="`, `"pwd="`, `"masks password"`, `"connection string mask"` (both repos): none. New.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| vj-meta | https://github.com/sankalphs/lci-difftest/actions/runs/48084999814 (meta1), https://github.com/sankalphs/lci-difftest/actions/runs/48084999879 (meta2) | finding 1, finding 2, finding 3, tag_str (comment #107); exit-code noise | same |
| vj-time | https://github.com/sankalphs/lci-difftest/actions/runs/48085010722 | MATCH | MATCH |
| vj-proc | https://github.com/sankalphs/lci-difftest/actions/runs/48086028745 | stdin kind (#61, closed), PWD (host env) | stdin kind (#61, closed), PWD (comment #500) |
| vj-min-inmeta | https://github.com/sankalphs/lci-difftest/actions/runs/48086038964 | finding 1, finding 2 | finding 1, finding 2 |
| vj-min-mainexpr | https://github.com/sankalphs/lci-difftest/actions/runs/48086049927 | finding 3 | finding 3 |
| vj-change | https://github.com/sankalphs/lci-difftest/actions/runs/48086020571 | finding 4 (rwp, gone, tw.post2), finding 5 (fu, fd, fdf) | same |
| vj-min-postreload | https://github.com/sankalphs/lci-difftest/actions/runs/48086462617 | finding 4 | finding 4 |
| vj-min-planrecheck | https://github.com/sankalphs/lci-difftest/actions/runs/48086474505 | finding 5 | finding 5 |
| vj-min-pwdmask | https://github.com/sankalphs/lci-difftest/actions/runs/48087538891 | finding 6 | finding 6 |

## Comment candidates

- **#107** (closed; YAML tags), or a new low issue: an action.yml with any tag (`default: !!str 010`) fails the step on GitHub:
  `action.yml: Unexpected tag 'tag:yaml.org,2002:str'` and `Failed to load .../action.yml` (the runner's
  action reader refuses every tag, also core tags on plain scalars, unlike the workflow reader). lci runs the action
  (`INPUT_A` = `010`, outcome success). Main has `Unexpected tag` in `internal/workflow/scalar.go:247` (custom tags); whether it now refuses core tags in action.yml is not checked. `vj-meta` `meta2.yml` case `tag_str`, https://github.com/sankalphs/lci-difftest/actions/runs/48084999879 (both OSes).
- **#500** (Linux PWD): a local node action also gets `PWD` (= the workspace) in lci on Linux; GitHub gives node
  actions no `PWD` on both OSes. `vj-proc`, markers `pp.wdenv`/`other.wdenv` (GitHub `none`, lci Linux `same`,
  Windows `differs` = host value, ADR 0032), https://github.com/sankalphs/lci-difftest/actions/runs/48086028745.

## Notes

- `failing exit codes GitHub=[] lci=[1, ...]` rows are harness noise (GitHub logs no exit code for node actions; yg.md).
- The harness keeps one value per marker key; a post that prints the same key as main hides a missing post run. Read
  the lci `result.json` step list for posts.
- First vj-change publish had a YAML error in my own workflow (GitHub 0 jobs, lci `config.workflow_invalid`); fixed and rerun.

## Checked and matching

- vj-time (both OSes, markers present on both sides): main step hits its step `timeout-minutes: 1`: outcome
  `failure/failure`, job `failure`; posts with `post-if` default, `always()`, `failure()` run, `success()` and
  `cancelled()` do not; the timed-out action's own post runs. Job `timeout-minutes: 1` during a node main step:
  `if: always()` step sees `job.status` `cancelled`; posts with default, `always()`, `cancelled()` run, `success()` and
  `failure()` do not.
- vj-meta (outcome per case equal on both OSes): fail on both: `inputs`/`outputs` as sequence, null or scalar
  value, input `~`, `default` mapping/sequence, `name` mapping, node `runs` with `steps`/`image`/`args`/`env`/unknown
  key, `runs` scalar/sequence/missing, `using: 24`, `using: ~`, `main` sequence, `Runs:`, `Using:`/`Main:`, duplicate
  `main`, `a`/`A` inputs, anchors (scalar and mapping alias), merge key, two documents, empty file, comment-only file.
  Pass on both: `default: ~`, `default: yes`, unknown input key, `name: 42`, `main: 123` (file `123`), UTF-8 BOM,
  UTF-16LE with BOM, a tab in a flow mapping, top-level `Inputs:` (ignored).
- vj-proc: `GITHUB_ACTION` = step id in main and post (`pp`, `other`); `post-if: github.action == 'pp'` runs only
  the `pp` post; `STATE_k` in post; `process.platform/arch/release.name`; no IPC channel; `PATH` does not hold the
  node directory; `os.tmpdir()` is not `RUNNER_TEMP`; stdin read gives EOF at once (`eof:0`).
- vj-change: an action made by an earlier step (with post) runs and its post runs; bad YAML fixed by an earlier step;
  node -> composite and composite -> node rewrites; main/post script content changed between two uses; an action that
  gets `post:` only after its main ran registers no post; main that deletes its post script (post fails, job fails).

## Ruled out

- vj-proc stdin kind: GitHub gives node actions and run steps a pipe (`fifo`) on Linux; lci gives the null device
  (`chr`). Read gives EOF on both. This is #61 (closed); 5b2d0a9 still has the null device.
- vj-proc Windows `wdenv=differs`: host `PWD` passes through (ADR 0032).
