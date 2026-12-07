# zy: lifecycle of self-written JavaScript actions (pre / main / post)

lci version: Windows `lci 0.0.0-dev+5b2d0a9`, WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (both 5b2d0a9).

Method: GitHub runs `runs.pre` only for repository actions (it warns "`pre` execution is not supported
for local action"; lci matches). So the fixtures call their own actions as remote actions,
`sankalphs/lci-difftest/.github/actions/<x>@fx/<fixture>` (`.lci.yml` `remote_actions: true`), as zw-astate does.
lci resolves a branch ref with `git ls-remote` on each run and caches by commit, so a re-push gets fresh code.
Generators: `findings/zy_gen.py` (big fixtures), `findings/zy_min.py` (minimal ones). Compact compare:
`python findings/zy_cmp.py <fixture> [windows|linux] [job]` (lists Pre steps first; see "Ruled out").

## 1. The pre hook (and its post) of a step skipped by a plan-time `if:` does not run

- OS: both.
- Fixture: `zy-min-pre-skip` (found in `zy-js-life`, step `s`).

```yaml
# .github/actions/act/action.yml: runs: {using: node20, pre: pre.js, main: main.js, post: post.js}
# each script appends "<phase>:<tag>" to $RUNNER_TEMP/zy-seq.txt and prints DIFF::<tag>_<phase>=<sequence>
jobs:
  skip:
    runs-on: ${{ matrix.os }}   # ubuntu-latest, windows-latest
    steps:
      - if: false
        uses: sankalphs/lci-difftest/.github/actions/act@fx/zy-min-pre-skip
        with: {tag: F}
      - if: github.ref == 'refs/heads/nope'
        uses: sankalphs/lci-difftest/.github/actions/act@fx/zy-min-pre-skip
        with: {tag: G}
      - if: steps.none.outputs.x == 'y'
        uses: sankalphs/lci-difftest/.github/actions/act@fx/zy-min-pre-skip
        with: {tag: D}
      - shell: bash
        run: echo "DIFF::main_step=ran"
```

- Reproduce: `python harness/difftest.py all zy-min-pre-skip`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47728804024): the pre phase runs
  all 3 pre hooks (only `pre-if` decides, not the step `if:`): `pre:F,pre:G,pre:D`. The 3 main steps are skipped.
  The 3 posts run, because each pre hook registered its post: `post:D,post:G,post:F`.
  Steps: 3 x `Pre Run ...` success, 3 x `Run ...` skipped, 3 x `Post Run ...` success.
- Actual (lci, Windows and WSL): only D (a run-time `if:`) gets its pre and post: `pre:D`, `post:D`.
  F (`if: false`) and G (`if:` that the planner decides) get no `Pre Run` and no `Post Run` step.
  The run is green on both sides.
- Impact: an action whose pre hook sets up something (harden-runner style, a cache restore, a login) loses
  its pre and its post cleanup under `if: false` and `if: github.ref == ...` (tested). From `if.go`, every
  plan-time `if:` (for example `matrix.os == ...`) is expected to do the same (not tested). Side effects of the pre (env, PATH, state) differ for all later steps.
- Likely cause: `internal/runner/pre.go:111-116` (`runPres` skips `!runnable(ps)`), with
  `internal/runner/step.go:177` (`runnable` needs `ps.Status == StatusRun`). The planner sets
  `StatusSkip`/`ReasonIfFalse` for a plan-time false step `if:` (`internal/planner/steps.go:94`, via `evalIf` in `if.go:21`).
  ADR 0114 says lci runs the pre hook "of each fetched node or docker action of a job step"; it does not exclude skipped steps.
  The pre phase should take steps skipped by `ReasonIfFalse` too.
- Duplicate check: no match on sankalphs/lci (`pre if false`, `pre hook skipped`, `runs.pre skipped step`).
  Sathvikar01/lci#773 (closed) fixed "pre hook does not register its post when the main step is skipped"
  with `if: false`. Its report says the pre runs. In 5b2d0a9 the pre itself does not run for a plan-time
  false `if:`; the #773 fix works only for a run-time false `if:` (tag D). Regression or incomplete fix.
  Close match on sankalphs/lci: #150 (an unresolvable action under `if: false` is not resolved; GitHub fails
  Set up job). Same root idea (lci does not prepare plan-time-skipped steps), different symptom.
- Worth an issue: yes.

## 2. Post steps run in reverse main-step order; GitHub uses reverse registration order (a pre hook registers its post at job start)

- OS: both.
- Fixture: `zy-min-post-order` (found in `zy-js-life` and `zy-js-comp`).

```yaml
# nopre:   runs: {using: node20, main: main.js, post: post.js}
# withpre: runs: {using: node20, pre: pre.js, main: main.js, post: post.js}
jobs:
  order:
    runs-on: ${{ matrix.os }}   # ubuntu-latest, windows-latest
    steps:
      - uses: sankalphs/lci-difftest/.github/actions/nopre@fx/zy-min-post-order
        with: {tag: B}
      - uses: sankalphs/lci-difftest/.github/actions/withpre@fx/zy-min-post-order
        with: {tag: A}
```

- Reproduce: `python harness/difftest.py all zy-min-post-order`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47728809340):
  `pre:A, main:B, main:A, post:B, post:A`. The pre hook of A registers A's post at job start; B's post is
  registered by its main step later. Posts run in reverse registration order, so B's post runs first.
  Steps: `Post Run .../nopre`, then `Post Run .../withpre`.
- Actual (lci, Windows and WSL): `pre:A, main:B, main:A, post:A, post:B` (reverse main-step order).
- Same cause in the big fixtures:
  - `zy-js-life` (run https://github.com/sankalphs/lci-difftest/actions/runs/47728367037 , job `order`): GitHub
    `post:PF,PS,PR,C,PL,PJ,PE,S,B,A` (posts without a pre that ran come first), lci `post:PL,PF,PS,PR,PJ,PE,C,B,A`.
  - `zy-js-comp`: a remote composite whose nested remote action has a pre gets its post registered at job
    start. GitHub runs `Post Run ./.github/actions/comp` (local composite, later registration) first, then
    `Post Run sankalphs/.../comp`; lci runs them the other way.
  - The order changes what each post sees: GITHUB_ENV / GITHUB_PATH written by an earlier post
    (`*_post_zyenv`, `*_post_path` markers differ).
- Likely cause: `internal/runner/action.go:388-400` (`nodeAction`): the main step deletes the post that the
  pre hook registered (`delete(lr.prePosts, s)`) and appends a new post at its own position in `lr.posts`.
  `registerPrePost` (`internal/runner/pre.go:178`) keeps the post in a map, not in `lr.posts` at pre time.
  The docker path has the same shape (`internal/runner/docker.go:107-146`). Fix idea: append the post to
  `lr.posts` when the pre hook registers it; the main step then updates its state/env, not its position.
- Duplicate check: no match on sankalphs/lci (`post order pre`, `post steps order`, `post registered`, `pre phase`)
  or Sathvikar01/lci (`post order`; #773 is the registration bug, not the order).
- Worth an issue: yes (medium: cleanup order between, e.g., checkout-like actions and actions with a pre hook).

## 3. Posts of node actions inside a composite action are separate steps named after the inner action; GitHub has one "Post Run <composite>" step

- OS: both.
- Fixture: `zy-min-comp-post` (found in `zy-js-comp`).

```yaml
# .github/actions/n:    runs: {using: node20, main: main.js, post: post.js}
# .github/actions/comp: runs: {using: composite, steps: [{uses: ./.github/actions/n, with: {tag: X}},
#                                                         {uses: ./.github/actions/n, with: {tag: Y}}]}
jobs:
  comp:
    runs-on: ${{ matrix.os }}   # ubuntu-latest, windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/comp
      - shell: bash
        run: echo "DIFF::after=ran"
```

- Reproduce: `python harness/difftest.py all zy-min-comp-post`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47728814430): one step
  `Post Run ./.github/actions/comp` that runs the inner posts (Y then X) inside it.
- Actual (lci, Windows and WSL): two steps `Post Run ./.github/actions/n`, `Post Run ./.github/actions/n`.
  The post order (Y, X) and markers match; only the step list (names, count, step numbers) differs.
- Likely cause: `internal/runner/action.go:396-400` appends each nested post to the job-level `lr.posts`
  with the inner step name (`sr.Name`); GitHub registers one post step for the composite step and runs the
  nested posts in it. The order part of a mixed case (composite post registration time) is finding 2.
- Duplicate check: no match (`post step composite`, `Post Run composite`); Sathvikar01#191/#557 are post-if
  scope, not the step list.
- Worth an issue: low (report shape only: step list, `lci trace`, step numbers).

## Covered by filed issues (not reported again)

- `GITHUB_ACTION` of a node action inside a composite: GitHub = the composite step id (`lc`, `rc`), lci = the
  inner step id (`inner`) or unset (no id): #33 (B) and #130.
- `GITHUB_ACTION_PATH` of a node action inside a composite: lci unset, GitHub set (to another path): #64.
- Runner-made annotations missing: `save-state` deprecation, "`pre` execution is not supported for local
  action", Node.js 20 forced to 24: #99, #62.

## Matches (no diff on either host)

- Pre phase: order of pre hooks, pre at job start before any step, `pre-if` reading job `env:`, step `env:`,
  `runner.os`, empty `steps` (false), `false`; default `post-if` always().
- `post-if`: `success()`, `failure()`, `cancelled()`, `inputs.tag`, `steps.<id>.outcome` (`zy-js-fail` job
  `mainfail`); `env.ZY_LATE` set later by GITHUB_ENV (`zy-js-life` job `order`, action `plate`).
- A failing pre fails the job before the main steps; posts still run; `if: always()` steps run.
- A failing post fails the job; a later `post-if: success()` post is skipped.
- `continue-on-error: true` on a step whose pre, main or post fails: job success (3 jobs).
- A main step skipped after a failure: its post still runs (pre registered it); a pre skipped by `pre-if`
  (runtime false): the main step registers the post.
- `GITHUB_STATE` file (plain `a=b==c`, heredoc with newline and `=`) and `::save-state` with `%0A`:
  STATE_* in main and post, pre state passed to main and post. (Two states for two uses of one action:
  not shown here, the state values hold no tag; i-js-post covers it.)
- Outputs written in pre are not visible (`steps.a.outputs.pre_out` empty on both); main outputs visible.
- GITHUB_ENV / GITHUB_PATH written in pre are visible to the main steps; written in a post, visible to
  later posts (when the order is the same).
- `INPUT_*` in pre/main/post, incl. a default `${{ github.job }}` and a `with:` that reads
  `steps.<later>.outputs` / `env.ZY_LATE` (empty in pre, evaluated again for the post).
- `GITHUB_ACTION` of remote actions with id, without id (`__sankalphs_lci-difftest`, `_2`) in all phases;
  `GITHUB_ACTION_PATH` unset for node actions (both); working directory = GITHUB_WORKSPACE in all phases.
- node20 and node24 remote actions ran in WSL (lci tool-cache node).

## Ruled out / harness notes

- lci lists `Pre Run` steps after the main steps in its result (`flushPre`, pre.go:167); they run first
  (markers prove it). Documented in ADR 0114. `zy_cmp.py` moves them first. Not reported.
- The harness lists `failing exit codes GitHub=[] lci=[1]` for node action failures: known noise (i.md).
- Run step display names: GitHub shows `Run echo "DIFF::show_a=|A-main"` (expressions evaluated), lci the
  raw `${{ steps.a.outputs... }}`. Outside this topic; not checked for duplicates in depth.
- GitHub caps annotations at 50 per job (`zy-js-life`: GitHub 50, lci shows `A_post`/`B_post` warnings that
  GitHub dropped). A GitHub limit that lci does not apply; not covered by #99. Not reduced, not reported.
- Error annotations of a failing pre, main or post (`zy-js-fail`, all jobs) match on both hosts; only the
  runner-made warnings differ (#99, #62).
- Job summaries written by pre/post were not compared (the harness does not compare GITHUB_STEP_SUMMARY).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| zy-js-life | diffs: findings 1, 2; #99 annotations | diffs: findings 1, 2; #99 | 47728367037 |
| zy-js-fail | MATCH (Pre-step position, exit-code noise only) | MATCH (same) | 47728375896 |
| zy-js-comp | diffs: findings 2, 3; #33/#130, #64 | same | 47728382669 |
| zy-min-pre-skip | diff: finding 1 | diff: finding 1 | 47728804024 |
| zy-min-post-order | diff: finding 2 | diff: finding 2 | 47728809340 |
| zy-min-comp-post | diff: finding 3 | diff: finding 3 | 47728814430 |
