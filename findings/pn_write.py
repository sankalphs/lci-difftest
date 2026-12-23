"""Writes findings/pn.md, findings/issues-pn.json and findings/pn_c<N>.md."""
import json, os, re
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
OLD = '5b2d0a9 behaves the same, so this is not "(main only)".'
BG = 'lci 5b2d0a9 refuses background steps, so this is not a regression.'
def rd(p): return open(os.path.join(R, 'fixtures', p)).read().rstrip()

F = []
def add(fx, title, yaml, exp, act, cause, vers, dup, intro=''):
    k = f'pn{len(F) + 1}'
    b = (intro + ' ' if intro else '') + f'Minimal workflow (fixture `{fx}`):\n\n```yaml\n{yaml.strip()}\n```\n\n**Expected (GitHub):** {exp}\n\n**Actual (lci):** {act}\n\n**Likely cause:** {cause}\n\n**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares\n# or by hand\ngit clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\nlci run --json --os-policy strict --no-cache\n```\n\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). {vers}\n'
    F.append((dict(key=k, fx=fx, title=title, body=b, label='bug'), dup))

add('pn-min-needsfilter',
 "Job `if:`: on GitHub `needs` also holds the indirect needs (the needs of the needed jobs), so `always() && !contains(needs.*.result, 'failure')` skips a job that lci runs",
 """
on: push
jobs:
  a: {runs-on: ubuntu-latest, outputs: {o: oa}, steps: [{run: exit 1}]}
  s: {if: false, runs-on: ubuntu-latest, steps: [{run: echo s}]}
  b: {needs: [a, s], if: always(), runs-on: ubuntu-latest, outputs: {o: ob}, steps: [{run: echo b}]}
  no_failure:                       # GitHub: skipped, lci: runs
    needs: b
    if: always() && !contains(needs.*.result, 'failure')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::ran=yes"'}]
  failure:                          # GitHub: runs, lci: skipped
    needs: b
    if: always() && contains(needs.*.result, 'failure')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::ran=yes"'}]
  outputs:                          # GitHub: runs, lci: skipped
    needs: b
    if: always() && contains(needs.*.outputs.o, 'oa')
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::ran=yes"'}]
# skipped.yml: a fails, b (needs: a) is skipped, and jobs with `needs: b` use
# contains(needs.*.result, 'failure'), contains(toJSON(needs), 'failure'), needs['a'].result == 'failure'
# (GitHub: run, lci: skipped) and join(needs.*.result, ',') == 'skipped' (GitHub: skipped, lci: runs)
""",
 f"""{RUN}51254994784 (`passed.yml`) and {RUN}51254994806 (`skipped.yml`). In a job `if:` (also the `if:` of a job that calls a workflow) the `needs` context has every job above, with result and outputs. `no_failure` is skipped; `failure`, `outputs` and `needs['a'].result == 'failure'` are true although `a` is not in `needs:`.""",
 "the `needs` of a job `if:` has only the direct needs: `no_failure` runs (a deploy guard that GitHub closes is open: false green), `failure`, `skipped`, `outputs`, `contains`, `json` and `direct` are skipped with `skip:if-false` (a report or rollback job never runs).",
 f"""`internal/runner/runner.go` (`Needs` of the job `if:` context, built from the direct needs) and `internal/planner/plan.go` / `internal/planner/callif.go:Scoped` (`c.Needs` only for `own` / `direct`). `Context.Graph` already has all of them for `success()` and `failure()`; the `if:` needs the same set.

Limits, measured in {RUN}51255177975 (`pn-needsscope`): only the `if:` sees them. The job `name:`, matrix, job `continue-on-error`, the `with:` of a call and everything in the steps see the direct needs, as lci does. Inside a called workflow the `if:` sees the jobs above it in that workflow, not the needs of the caller. A caller sees a call as one job, not its called jobs.""",
 OLD, 'none found. #245, #246 and #463 (closed) are about `success()`/`failure()`, which already see all ancestors. lci commit 98c9851 made the needs of a called job direct-only on purpose; its test has no GitHub run as evidence for the `if:`.')

add('pn-min-coeinputs',
 '`continue-on-error: ${{ inputs.x }}` on a step that uses a composite action: GitHub reads the inputs of the action, not of the workflow, and fails the job; lci tolerates the failure (false green)',
 """
# .github/workflows/_called.yml
on:
  workflow_call:
    inputs: {soft: {type: boolean, default: true}}
jobs:
  comp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {id: s, uses: ./.github/actions/c, continue-on-error: "${{ inputs.soft }}"}   # composite, `run: exit 1`
      - run: echo "DIFF::next=ran ${{ inputs.soft }}"
      - {if: always(), run: 'echo "DIFF::s=${{ steps.s.outcome }}/${{ steps.s.conclusion }}"'}
# .github/workflows/w.yml
on: push
jobs:
  call: {uses: ./.github/workflows/_called.yml}
  after:
    needs: call
    if: always()
    runs-on: ubuntu-latest
    steps: [{run: 'echo "DIFF::call=${{ needs.call.result }}"'}]
""",
 f"""{RUN}51256521983 (`failure`). `s=failure/failure`, the next step is skipped, `call=failure`. The runner evaluates `continue-on-error` after the action ran, in the scope of the action, where `inputs.soft` is null: `The template is not valid. ... Unexpected value ''` and `The step failed and an error occurred when attempting to determine whether to continue on error.`

Other jobs of the same run, all `failure` on GitHub and green in lci:

- `same_name`, `same_true`: the action has an input `soft` too; GitHub reads that one (`inputs.soft == true` is false; `${{{{ inputs.soft }}}}` is the string `'true'`, which is refused).
- `nested`: the same for a composite inside a composite: `continue-on-error: ${{{{ inputs.soft == 'true' }}}}` reads the inner action.

A node action (`node`) and a `run:` step (`run_step`) with the same expression are tolerated on both sides.""",
 "`next=ran true`, `s=failure/success`, `call=success`, exit 0: a dry-run or soft-fail switch works in lci and never works on GitHub. Found in a realistic pipeline (`pn-real2`, " + RUN + "51255946572: `continue-on-error: ${{ inputs.dry-run }}` on a smoke test action).",
 "`internal/runner/step.go`, before `boolValue(s.ContinueOnError, &c)`: for a composite step only `c.Steps` is replaced with `sr.actionSteps` (#297). `c.Inputs` must be the action's inputs too (`cc.Inputs` in `internal/runner/action.go:composite`). The runner also drops `secrets` and `needs` in that scope; that part is from the lci code, not measured here.",
 OLD, 'none found. #297 (closed) fixed the same thing for `steps` only.')

add('pn-min-ctlname',
 "Background steps: on GitHub a `wait:`, `cancel:` or `parallel:` step has a `steps` entry under its display name; with the `name:` of a background step's id it changes that step's outcome, and it counts in `steps.*.outcome`",
 rd('pn-min-ctlname/.github/workflows/w.yml'),
 f"""{RUN}51253406437: job `coe` gives `build=[success/success/u1]` and `fallback` is skipped: the wait step named `build` overwrites the outcome of the step with id `build` (its outputs stay). Job `cancel` gives `server=[success]`.

The entries, from `pn-min-ctlentry` ({RUN}51253237960), `toJSON(steps)`: `a`, `my wait`, `Cancel`, `p`, `Parallel group`, `q`, `b`, `Wait`, `Wait for all`, each control step with outcome and conclusion `success`. The `id:` of the control step is not used (#862). In job `gate` there `!contains(steps.*.outcome, 'success')` is false, because the entry `Cancel` is `success`.""",
 "`build=[failure/success/u1]`, `fallback=ran`; `server=[cancelled]`; in `pn-min-ctlentry` the entries are `a`, `b`, `p`, `q` and `w` (the id), and `nothing_passed=ran`.",
 "`internal/runner/leg.go` (step loop) stores the result of `r.control` under `ps.ID`. GitHub stores it under the display name of the control step (`Wait`, `Wait for all`, `Cancel`, `Parallel group` or its `name:`). A fix of #862 that only removes the entry leaves this difference.",
 BG, '#862 (open) is about the entry under the `id:`; it says that GitHub keeps no entry at all, which this shows to be incomplete.',
 'Background steps (#701, ADR 0196), next to #862.')

add('pn-min-bgcancelrace',
 'A background step that must be skipped (`if: false`, or after a failed step) and is then the target of `cancel:` is sometimes `cancelled` instead of `skipped` in lci (race)',
 rd('pn-min-bgcancelrace/.github/workflows/w.yml'),
 f"""{RUN}51253231675: the background step is `skipped` in all 16 legs and no leg prints `cancelled=yes`.""",
 "the result changes from run to run. Three runs in a row: `cancelled` in 3, 1 and 6 of 8 legs of `j` and in 3, 2 and 3 of 8 legs of `after_failure`; in those legs the step `if: steps.srv.outcome == 'cancelled'` runs. An `if:` that tests this outcome, and `toJSON(steps)`, are not deterministic.",
 "`internal/runner/background.go:startBackground`: `if:` is evaluated in the goroutine (`r.step`), after a `select` between a free slot and `ctx.Done()`. When `cancel:` stops the context first, or both are ready, the step gets `StatusCancelled` and its `if:` is never read. GitHub decides `if:` before the step goes to the background. Evaluating `if:` in the step loop also covers #863 and part of #867.",
 BG, 'none found. #863 and #867 (open) have the same root (`if:` is evaluated in the goroutine) with other effects.',
 'Background steps (#701, ADR 0196).')

add('pn-min-nestpostenv',
 '(low) Post step of a node action two composite actions deep: lci adds the `env:` of the inner `uses:` step; GitHub evaluates the post only with the `env:` of the outermost composite step and of the action step itself',
 """
# .github/workflows/w.yml
on: push
env: {A: job, B: job, C: job}
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - {uses: ./.github/actions/outer, env: {A: step}}
# .github/actions/outer/action.yml
runs:
  using: composite
  steps:
    - {uses: ./.github/actions/inner, env: {B: outer}}
# .github/actions/inner/action.yml
runs:
  using: composite
  steps:
    - {uses: ./.github/actions/node, env: {C: inner}, with: {tag: "in-inner-${{ env.A }}"}}
# .github/actions/node: main.js and post.js print A, B and C
""",
 f"""{RUN}51255509648: `main.in-inner-step=step outer inner`, `post.in-inner-step=step job inner`: in the post `B` is the job value.""",
 "`post.in-inner-step=step outer inner`. The main step and the posts one composite deep (`in-outer`, `in-inner-job`, `direct`) are equal on both sides.",
 "`internal/runner/action.go:nodeAction`: `p.frameEnv = maps.Clone(lr.frame.env)` is the merged env of all frames around the action; for the post GitHub has only the env of the outermost composite step (the scope that `compositeScope` already gives for `steps` and `inputs`).",
 OLD, 'none found. #299 and #385 (closed) made the post use the contexts of the outermost composite; the env of the middle step was not covered.')

add('pn-min-tmplannot',
 "(low) No error annotation for a step that fails before it starts (expression error, missing `working-directory`, missing local action), and the exit code is lost when the step also wrote a bad file command line",
 rd('pn-min-tmplannot/.github/workflows/w.yml'),
 f"""{RUN}51254013275, error annotations per job:

| job | GitHub | lci |
|---|---|---|
| `run`, `composite` | `The template is not valid. <file> (Line, Col): ...`, and a warning `Encountered an error when evaluating display name ...` | none |
| `env`, `if`, `with` | `The template is not valid. ...` | none |
| `wdir` | `An error occurred trying to start process '/usr/bin/bash' with working directory '<workspace>/no/such'. No such file or directory` | none |
| `noaction` | `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '<workspace>/.github/actions/nope'. Did you forget to run actions/checkout before running your local action?` | none |
| `coe` | `The template is not valid. ...`, `The step failed and an error occurred when attempting to determine whether to continue on error.`, `Process completed with exit code 1.` | only the last one |
| `file_command` | `Invalid format 'bad line'`, `Unable to process file command 'output' successfully.`, `Process completed with exit code 4.` | the first two; `Process completed with exit code 4.` and the exit code are missing |""",
 "see the table. The conclusions are equal. `result.annotations` has no entry for these failed steps; the message is only in `failures[].error`.",
 "`internal/runner/step.go`: these errors return through `sr.Error` and never reach `lr.annotate`/`issue`. The `timeout-minutes` error (job `timeout`) does make its two annotations, so the same call is missing for the others. For `file_command` the annotation at `Process completed with exit code %d.` is skipped when the file commands gave an error. The text after `The template is not valid.` can stay lci's own (as in ADR 0136).",
 OLD, 'none found. #99 (closed) added other runner-made annotations; #204 (closed) the display name warning for an explicit `name:`.')

add('pn-min-skipname',
 '(low) Name of a skipped job: GitHub does not evaluate a `name:` with an expression (`after ${{ github.event_name }}`); lci shows `after push`, or the text in another form',
 rd('pn-min-skipname/.github/workflows/w.yml'),
 f"""{RUN}51254019645, the names of the three skipped jobs:

| job | GitHub | lci |
|---|---|---|
| `after` (skipped because `fail` failed) | `after ${{{{ github.event_name }}}}` | `after push` |
| `deploy` (`if: false`) | `deploy to ${{{{ github.event_name }}}} ${{{{ (((github.ref_type == 'tag') && 'prod') \\|\\| 'dev') }}}}` | `deploy to ${{{{ github.event_name }}}} ${{{{ github.ref_type == 'tag' && 'prod' \\|\\| 'dev' }}}}` |
| `mx` (`if: false`, matrix) | `mx ${{{{ (matrix.a \\|\\| 'x') }}}}` | `mx ${{{{ matrix.a \\|\\| 'x' }}}}` |""",
 "see the table. Only the name differs; a tool that joins lci jobs with GitHub check runs by name does not find these.",
 "`internal/planner/plan.go` evaluates the leg name (`legName`) before it is known that the job is skipped, and `internal/runner/runner.go` keeps that name when the job is skipped at run time. For the form of the text: `expr.TemplateText` (used for step names, ADR 0136) already writes GitHub's parentheses.",
 OLD, 'none found. #39 and #204 (closed) are about the matrix values and the caller row of a skipped job.')

C = {
862: f"""One addition on main e0abca6 (Linux, Ubuntu 24.04): GitHub does keep a `steps` entry for a control step, but under its display name, not under its `id:`.

`toJSON(steps)` in fixture `pn-min-ctlentry` ({RUN}51253237960) has the keys `my wait` (a wait step with `id: w` and `name: my wait`), `Cancel`, `Parallel group`, `Wait` and `Wait for all`, each with outcome and conclusion `success`. They count in `steps.*.outcome`: `!contains(steps.*.outcome, 'success')` is false on GitHub after a `cancel:` step, true in lci.

A control step whose `name:` is the id of a background step overwrites that step's outcome (`pn-min-ctlname`, {RUN}51253406437): after `{{name: build, wait: build}}`, `steps.build.outcome` is `success` on GitHub although the step failed with `continue-on-error: true`; lci gives `failure`.

So the entry should move to the display name rather than go away.
""",
871: f"""A note for tests that compare `cancel:` with GitHub: GitHub itself has a race here, so one run is not enough evidence.

With `{{id: s, background: true, run: exec sleep 60}}`, `run: sleep 1`, `cancel: s`, the step is `cancelled` in most runs, but in others it is `failure`, with the annotation `The background step 'Run exec sleep 60' has timed out after 0 minutes.`, and the job fails. Seen in 4 of 8 legs of {RUN}51256764759 and 1 of 6 legs of {RUN}51257000560 (job `sleep`). In that last run a Python HTTP server and a script with `trap 'exit 0' INT` were `cancelled` in all 6 legs each.

lci always gives `cancelled` and a green job. That is the documented result, so no change is asked for; a workflow that cancels a step like this can be red on GitHub now and then.
""",
}

T = [  # fixture, runs, purpose, result
 ('pn-f1', 'generated, seed 101: 30 workflows', '217 jobs; 216 without a difference other than annotations. pn4'),
 ('pn-f2', 'generated, seed 202: 34 workflows', '232 jobs, 7 differ: skipped call outputs (#36), #863, GitHub cancel race; annotations pn6'),
 ('pn-f3', 'generated, seed 303: 38 workflows', '269 jobs, 3 differ: pn4, #863; annotations pn6'),
 ('pn-f4', 'generated, seed 404: 36 workflows', '283 jobs, 23 differ: pn1, pn5, #863, GitHub cancel race and its fail-fast, and two files of the generator that shared a concurrency group (no bug)'),
 ('pn-f5', 'generated, seed 505: 38 workflows', '272 jobs, 4 differ: pn4, GitHub cancel race, one post row (note below); annotations pn6'),
 ('pn-real1', 'CI, release and e2e pipelines with planted failures', '27 jobs, results equal; 3 differ only in default step names (#938)'),
 ('pn-real2', 'multi-service pipeline and quality gate with planted failures', '20 jobs, 2 differ: pn2'),
 ('pn-needsscope', 'which fields see indirect needs', 'pn1'),
 ('pn-needsrunson', '`runs-on`, `env`, `outputs` with `needs.*`; cancel of `exec sleep`', '`needs.*` equal; GitHub cancel race'),
 ('pn-min-needsfilter', 'pn1', 'differs'), ('pn-min-coeinputs', 'pn2', 'differs'), ('pn-min-ctlname', 'pn3', 'differs'), ('pn-min-ctlentry', 'pn3', 'differs'),
 ('pn-min-bgcancelrace', 'pn4', 'differs (race)'), ('pn-min-nestpostenv', 'pn5', 'differs'), ('pn-min-tmplannot', 'pn6', 'differs'), ('pn-min-skipname', 'pn7', 'differs'),
 ('pn-min-callskipout', 'outputs of a call whose jobs are all skipped', 'differs; known, #36'),
 ('pn-min-cancelrace', 'cancel of sleep, server, trap', 'GitHub race, comment on #871'),
 ('pn-min-postwith', 'post step when `with:`/`env:` cannot be evaluated', 'MATCH'),
]
json.dump([f for f, _ in F], open(os.path.join(D, 'issues-pn.json'), 'w'), indent=1, ensure_ascii=False)
for n, t in C.items(): open(os.path.join(D, f'pn_c{n}.md'), 'w').write(t)
o = ["""# PN: whole-workflow combination fuzz, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tools: `findings/pn_gen.py <fixture> <seed> [files]` (generator of
valid workflows: job graph, matrix, calls, concurrency, step features, local actions, artifacts, background steps, `cache-mode`, `permissions`),
`findings/pn_run.py` (push, run, fetch logs in parallel), `findings/pn_cmp.py <fixture> [-v]` (ordered comparison with the known differences taken
out), `findings/pn_ann.py` (annotations), `findings/pn_write.py` (writes this file, `issues-pn.json` and `pn_c<N>.md`).
"""]
for f, dup in F:
    o.append(f"\n## {f['key'][2:]}. {f['title']}\n\n- Key {f['key']}. OS: linux.\n- Duplicate check: {dup}\n\n{f['body']}")
o.append('\n## Fixtures\n\n| fixture | purpose | linux | GitHub runs |\n|---|---|---|---|\n')
for fx, p, r in T:
    u = [x['url'].split('/')[-1] for x in json.load(open(os.path.join(R, 'out', fx, 'gh.json')))['runs']]
    o.append(f"| `{fx}` | {p} | {r} | {', '.join(u) if len(u) < 5 else f'{min(u)} to {max(u)} ({len(u)} runs)'} |\n")
o.append(f"""
"Differ" leaves out annotation counts and the differences that `pn_cmp.py` normalizes: key order in `toJSON` (ADR 0117), the caller row of a call
(ADR 0136), names of skipped jobs (pn7), control step entries (pn3), empty post rows of composites, and jobs in which GitHub's own cancel race shows.

## Comment candidates

- #862 (`pn_c862.md`): the entry exists under the display name.
- #871 (`pn_c871.md`): GitHub's `cancel:` of a bare `sleep` sometimes ends as `failure` and fails the job. A note, not a bug in lci.

## Notes

- Outputs of a call whose called jobs are all skipped (`pn-min-callskipout`, {RUN}51254006217) are empty in lci: known, #36 has a comment of today. New detail: for a matrix caller GitHub lists `legs (false) / scan`, lci `legs / scan` (#886 is the same for legs that run).
- A node action whose `with:` cannot be evaluated gets a failed post row on GitHub (`pn-f5` w02, job `j3`); lci has no such row. The job fails on both sides. With `continue-on-error: true` the results are equal (`pn-min-postwith`).
- GitHub shows an empty `Post Run <composite>` row for a composite that holds a local action; lci shows none (display only).

## Not verified

- pn1: whether `runs-on`, `timeout-minutes` and `concurrency` see indirect needs was tested in one job (`pn-needsrunson`); only `runs-on` gave an observable result (direct needs only).
- pn2: `secrets`, `needs` and `github.action_path` in the same scope.
- pn3: a display name that differs from the id only in case, after a failed step.
- Nothing was tested on Windows.
""")
open(os.path.join(D, 'pn.md'), 'w').write(''.join(o))
