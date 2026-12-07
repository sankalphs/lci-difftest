# YS findings: action lifecycle (pre/post, STATE, INPUT_*, composite)

lci: Windows and WSL `lci` at commit 5b2d0a9. All runs with `--parallel 1`.

Method: node24 actions with `pre:`/`post:`/`pre-if:`/`post-if:` print `DIFF::<phase>_<tag>=ran`, the position
`DIFF::<phase>_<tag>_n=<N>` (a per-job counter file in `RUNNER_TEMP`), the `STATE_*` values they see, and write
GITHUB_STATE/OUTPUT. GitHub runs `runs.pre` only for repository actions, so pre cases call
`sankalphs/lci-difftest/.github/actions/<x>@fx/<fixture>` with `remote_actions: true` in `.lci.yml`.
Helpers: `findings/ys_mk.py <fixture> <side> <job> [prefix]` (GitHub vs lci markers for one job),
`findings/ys_gen2.py`, `findings/ys_gen3.py` (fixture generators).

## 1. (low) Posts of node actions in a composite nested 2+ levels deep: GitHub evaluates post-if and with: in the outermost composite's scope; lci uses the innermost composite's scope

- OS: both. lci 5b2d0a9.
- Minimal fixture: `fixtures/ys-min-deeppost` (branch fx/ys-min-deeppost).

```yaml
# .github/actions/nplain: node24, main+post, input tag (post prints DIFF::post_<INPUT_TAG>)
# .github/actions/nif:    same + post-if: inputs.flag == 'yes'
# .github/actions/nboom:  same + post-if: steps.boom.outcome == 'failure'
# .github/actions/inner (composite): inputs pre (required), flag
#   - uses: ./.github/actions/nplain  with: {tag: '${{ inputs.pre }}_plain'}
#   - uses: ./.github/actions/nif     with: {tag: '${{ inputs.pre }}_if'}
#   - uses: ./.github/actions/nboom   with: {tag: '${{ inputs.pre }}_boom'}
#   - {id: boom, shell: bash, run: exit 1}
# .github/actions/outer (composite): inputs flag
#   - uses: ./.github/actions/inner   with: {pre: deep, flag: '${{ inputs.flag }}'}
jobs:
  depth1:   # matrix ubuntu-latest, windows-latest
    steps:
      - uses: actions/checkout@v4
      - {uses: ./.github/actions/inner, continue-on-error: true, with: {pre: one, flag: 'yes'}}
  depth2:
    steps:
      - uses: actions/checkout@v4
      - {uses: ./.github/actions/outer, continue-on-error: true, with: {flag: 'yes'}}
```

- Reproduce: `python harness/difftest.py all ys-min-deeppost ys-min-deeppost3` (logs findings/out_ys_4.log,
  out_ys_6.log).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47875022869, both OSes):
  - depth1: posts `post_one_plain`, `post_one_if`, `post_one_boom` (the inner composite's inputs and steps).
  - depth2: posts `post__plain` and `post__if` only. The tag is `_plain`/`_if`: `${{ inputs.pre }}` is empty
    in the post. `nboom` gets no post: `steps.boom` is not visible. `nif` runs because the outer composite also
    has `flag: yes`. So GitHub evaluates the post with the outermost (depth-1) composite's contexts.
  - Depth 3 (`fixtures/ys-min-deeppost3`, https://github.com/sankalphs/lci-difftest/actions/runs/47876806802, both
    OSes): job step `top` (inputs `pre: TOP`, `flag: yes`) -> `mid` (with `pre: MID, flag: 'no'`) -> `inner`
    (with `pre: deep, flag: ${{ inputs.flag }}` = `no`). GitHub posts `post_TOP_plain` and `post_TOP_if` (the
    `top` scope: tag `TOP_*`, `inputs.flag == 'yes'` true), no `nboom` post. lci posts `post_deep_plain` and
    `post_deep_boom` (the `inner` scope; `nif` skipped because inner flag is `no`). So GitHub uses the scope of the
    composite step of the job (the outermost one), not the parent composite.
  - Also seen in `ys-life1` job `cdeepj` (run 47857778529): `cdeep` -> `cfail` (inputs `pre`, `flag`) -> node actions.
    `cdeep` has no inputs, so `post-if: inputs.flag == 'yes'` and `steps.boom.outcome == 'failure'` posts did not run;
    the `success()` / `!cancelled()` posts ran with tags `_success` / `_cancel`.
- Actual (lci, Windows and WSL): depth1 matches. depth2 runs `post_deep_plain`, `post_deep_if`, `post_deep_boom`:
  post-if and the tag use the innermost composite's scope (`deep`, `steps.boom`).
- Impact: low. A nested action that reads inner composite inputs/steps in post-if or with: gets other values on GitHub,
  so a post that runs in lci (green) can be skipped on GitHub, and the other way round. lci's view is the intuitive one;
  GitHub's looks like a runner quirk, but workflows see GitHub's.
- Likely cause: `internal/runner/action.go:609-616` (`runStage`): `c = *p.scope`, the scope of the composite that ran
  the main step, at any depth. GitHub uses the depth-1 composite step's scope. With #299 (b) (lci does not evaluate
  with: again inside composites) the tag keeps the main-time value.
- Duplicate check: #299 (b) covers with:/env: not evaluated again inside a composite (depth 1); it does not cover the
  post-if scope at depth 2. Sathvikar01#191/#557 (closed) set the composite scope for post-if (depth 1).
  Searched `nested composite post`, `post-if composite`, `post order composite` on sankalphs/lci and Sathvikar01/lci.

## 2. Repository node action inside a repository (remote) composite: its pre hook runs, but its post does not run when the main step is skipped (inner if:, composite skipped by if: or by an earlier failure); GitHub runs the post

- OS: both. lci 5b2d0a9. Severity: medium (a pre-started resource is never cleaned up; a failing post is a false
  green). A local composite that calls a repository action was not tested.
- Minimal fixture: `fixtures/ys-min-prepost` (branch fx/ys-min-prepost), `.lci.yml` `remote_actions: true`; the
  refs below read `fx/ys-min-prepost` there. First seen in `fixtures/ys-rpre2` (same content, refs `fx/ys-rpre2`).

```yaml
# .github/actions/full: node24, pre+main+post, input tag; each phase prints DIFF::<phase>_<tag>=ran
#   and DIFF::<phase>_<tag>_n=<position in the job>
# .github/actions/rif (composite): input go (default 'no')
#   - if: inputs.go == 'yes'
#     uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-rpre2   with: {tag: x1}
#   - uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-rpre2     with: {tag: x2}
# .github/actions/rc (composite):
#   - uses: sankalphs/lci-difftest/.github/actions/full@fx/ys-rpre2     with: {tag: y1}
jobs:            # each job: matrix ubuntu-latest, windows-latest; defaults.run.shell bash
  innerif:
    steps:
      - {uses: sankalphs/lci-difftest/.github/actions/rif@fx/ys-rpre2, with: {go: 'no'}}
  skipcomp:
    steps:
      - {id: z, run: echo "v=1" >> "$GITHUB_OUTPUT"}
      - {id: s, if: "steps.z.outputs.v == '2'", uses: sankalphs/lci-difftest/.github/actions/rc@fx/ys-rpre2}
  failcomp:
    steps:
      - run: exit 1
      - uses: sankalphs/lci-difftest/.github/actions/rc@fx/ys-rpre2
      - {if: always(), run: echo "DIFF::failcomp_always=ran"}
```

- Reproduce: `python harness/difftest.py all ys-min-prepost` (log findings/out_ys_6.log; first seen in out_ys_5.log).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47876796854 (ys-min-prepost) and
  https://github.com/sankalphs/lci-difftest/actions/runs/47875645874 (ys-rpre2), both OSes): the pre hook of
  every nested repository action runs at job start (`pre_x1_n=1`, `pre_y1_n=1`) and registers its post, so the post
  runs although the main step is skipped: `post_x1=ran` (`_n=5`, state `pre-x1|1`) in innerif, `post_y1=ran`
  (`_n=2`) in skipcomp and failcomp.
- Actual (lci, Windows and WSL): the pre hooks run (`pre_x1`, `pre_y1` match), but `post_x1` and `post_y1` never
  run. At job level the same case works (ys-life2 `ord` step `c`: skipped by a runtime `if:`, post runs on both).
- Impact: an action that starts something in pre (a daemon, a proxy, a mount, a lock) and stops or reports it in
  post leaves it running in lci when its composite step is skipped; a post that fails makes GitHub red and lci green.
- Likely cause: `internal/runner/pre.go:178-186` (`registerPrePost`) returns at once when `lr.frame != nil`
  ("The post of an action that a composite action calls is left to the main step"), so a skipped inner main step
  registers nothing. Residue of Sathvikar01#773 (closed: fixed only for job-level steps).
- Duplicate check: #198 is a pre hook that does not run (plan-time if, job level); here the pre runs and only the
  post is lost. #199 is post order. Sathvikar01#773 (closed) is the job-level case. Searched `pre hook composite`,
  `pre post skipped composite` on both repos.

## 3. (low) Posts in nested composite actions run in reverse main-step order; GitHub runs a nested composite's posts before the posts of the outer composite's own node actions

- OS: both. lci 5b2d0a9. No `pre:` involved (local actions), so not #199.
- Minimal fixture: `fixtures/ys-min-nestpost` (branch fx/ys-min-nestpost).

```yaml
# .github/actions/ps: node24 main+post, input tag; prints DIFF::<phase>_<tag>_n=<position in the job>
# a_out (composite): ps a1, a_in, ps a4     a_in: ps a2, ps a3
# b_out (composite): b_in, ps b3            b_in: ps b1, ps b2
# c1 (composite): ps c1, c2, ps c6          c2: ps c2, c3, ps c5     c3: ps c3, ps c4
jobs:            # a, b, c; each: matrix ubuntu-latest, windows-latest
  a:
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/a_out       # b: b_out, c: c1
```

- Reproduce: `python harness/difftest.py all ys-min-nestpost` (log findings/out_ys_5.log).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47875634115, both OSes; one step
  `Post Run ./.github/actions/<top>` per job):
  - a: `a3, a2, a4, a1`; b: `b2, b1, b3`; c: `c4, c3, c5, c2, c6, c1`.
  - Rule: in each composite's post, the posts of a nested composite run first (as one block), then the composite's
    own node-action posts in reverse order. (Job c ubuntu log was missing in the harness download; the job log
    fetched with `gh api .../jobs/146826416609/logs` gives the same order as Windows.)
- Actual (lci, Windows and WSL): plain reverse main order: a `a4, a3, a2, a1`; b `b3, b2, b1`;
  c `c6, c5, c4, c3, c2, c1`.
- Impact: low. Changes what each post sees when posts share state (GITHUB_ENV/PATH written by an earlier post,
  files, cleanup order of nested setup/teardown actions).
- Likely cause: `internal/runner/action.go:396-400` (`nodeAction`) appends every nested post to the job-level
  `lr.posts` at main time; GitHub keeps one post list per composite and adds a nested composite's list to its
  parent when the parent finishes. Same area as #200 (one `Post Run <composite>` step on GitHub); a fix for #200
  should keep this order.
- Duplicate check: #199 (pre registration order), #200 (post step names/count; its fixture has one level and the
  order matched). Searched `nested composite post`, `post order composite` on both repos.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| ys-life1 | https://github.com/sankalphs/lci-difftest/actions/runs/47857778529 | 24 diffs: cdeepj (finding 1), meta m2 (comment #162/#247) | same |
| ys-rem1 | https://github.com/sankalphs/lci-difftest/actions/runs/47857794598 | step list order only; rc_*_repo (comment #58) | same |
| ys-life2 | https://github.com/sankalphs/lci-difftest/actions/runs/47875013817 | ord post order (#199), nest post order (finding 3), comp_o5 (#233), noise | same |
| ys-min-deeppost | https://github.com/sankalphs/lci-difftest/actions/runs/47875022869 | depth2 (finding 1) | same |
| ys-min-nestpost | https://github.com/sankalphs/lci-difftest/actions/runs/47875634115 | post order a/b/c (finding 3) | same (c: GitHub log via API) |
| ys-rpre2 | https://github.com/sankalphs/lci-difftest/actions/runs/47875645874 | post_x1/post_y1 missing (finding 2) | same |
| ys-min-prepost | https://github.com/sankalphs/lci-difftest/actions/runs/47876796854 | post_x1/post_y1 missing (finding 2) | same |
| ys-min-deeppost3 | https://github.com/sankalphs/lci-difftest/actions/runs/47876806802 | depth3 (finding 1) | same |

## Comment candidates

- **#162** / **#247** `runs.post: ''` in a node24 action.yml: GitHub refuses the action ("Unexpected value ''",
  `Failed to load .../action.yml`, step fails); lci runs it as an action without post (outcome success, false green).
  ys-life1 meta m2, run 47857778529. Second possible target: #334 (runs.main/post that is not a file), but there the
  file name is non-empty; an empty value fits the "empty values pass" family better.
- **#58** (closed) Remote composite `run:` step: GitHub sets `GITHUB_ACTION_REPOSITORY` and `GITHUB_ACTION_REF` to `''`;
  lci leaves them unset (`${X-unset}` = `unset`). The earlier #58 comment was for local actions; this is a remote
  composite. ys-rem1 rc_A_repo, run 47857794598.
- **#199** confirmed again (ys-life2 `ord`, run 47875013817): GitHub posts g, d (main-registered) first, then k..a
  (pre-registered); lci posts in reverse main order. A post of a remote action whose `pre-if` was false
  (`prefl`: `failure()`) is registered at main time on GitHub, as for an action without pre.
- **#233** confirmed again: composite output `${{ env.CE }}` after an inner `GITHUB_ENV` write: GitHub `''`,
  lci `fromenvfile` (ys-life2 comp_o5).

## Notes

- ys-rem1/ys-life2 "steps differ" rows are the lci JSON step list order (pre steps listed after main ones). The `_n`
  markers show the real order: all pre hooks run first, in step order, before checkout, on both sides.
- `failing exit codes` rows (cfailj, cdeepj, comp: GitHub [1]/[3, 2], lci []; ord, prefail: GitHub [], lci [1]): the
  harness reads `exit_code` only from top-level lci steps (`harness/local.py:79`, codes -1 dropped), and a failed
  composite step returns -1 (`internal/runner/action.go:346`), so inner composite step codes are missing; GitHub logs no `Process completed with exit code` for node actions (see yg.md Ruled out). Outcomes and
  markers match. Harness view only.

## Checked and matching

- ys-life1 (markers read per job, both OSes): postout (with: of an early step evaluated again in its post sees later
  `steps.a.outputs.k=main` and `POSTENV_a=yes` written to GITHUB_ENV by an earlier post; outputs written in post
  (`pk`) are not in steps/job outputs; job output `env.POSTENV_a` = `yes`), state (a `run:` step's GITHUB_STATE
  write is not seen anywhere; a composite run step's state neither; node post sees only its own main's state),
  cfailj (depth-1 composite: post-if success()/failure()/steps.X/inputs.X/job.status/github.action_status/
  !cancelled(), 34 markers equal), cpassj, meta m1/m3/m4 (composite `post:`/`pre-if:` refused on both; post-if
  without post). regpost is vacuous (0 markers both sides): an `env:` expression error fails the step even with
  `continue-on-error`, on both sides, and stops the job. GitHub also shows a `Post Run ./.github/actions/rec` step for
  the `with:`-error step (w1) that only logs the template error again; lci lists no post step. No script runs on
  either side, so it is noted here only (step list / annotation, #99 family).
- ys-rem1: remote composite nesting (3 levels) with node pre/main/post, STATE per action, pre-if on step env,
  pre-if on inputs (skipped on both).
- ys-life2 (remote pre; per-job marker counts equal on both OSes, e.g. ord 85/91, rstate 49, prefail 19): all pres run at job start before checkout in step order; pre-if `runner.os`,
  `github.event_name == 'push' && success()`, `failure()` (skipped), job `env.*`, step `env.*`, `job.status`,
  `matrix.os`; pre state seen by main (`STATE_who=pre-x`, `STATE_p`) and post; a step skipped by a runtime `if:`
  still runs its post (pre registered it); outputs written by pre are not in `steps.<id>.outputs` on both sides.
  Pre failure (`prefail`): later pres still run (pre-if default always(); `success()` pre skipped), all main steps
  skipped except `if: always()`, posts of actions whose pre ran still run; job fails. Pre failure under
  `continue-on-error` (`prefailcoe`): job passes, mains run. Remote pre STATE (`rstate`): odd names (`my-dash`,
  `Mixed.Case`, `sp ace`), `a=b`, empty, padded, heredoc multiline with a blank line, duplicates, `::save-state::`;
  main sees pre state (`plain=p-s1`, `dup=second`, `ml=line1

line3`, `trail='  v  '`, `cmdst=viacmd-s1`), post sees
  main state on top (`plain=main-s1`, `dup=main`, `frommain`), two instances separate, a run step sees no STATE_.
  Composite (`comp`): outputs from run and node steps, missing step id (''), skipped/failed `continue-on-error`
  outcome/conclusion, `if: failure()`/`success()` after a continue-on-error failure, `working-directory`, step/job/
  caller env; failing composite (`cfx`): outputs of a failed composite, `if: always()`/`failure()` inner steps.
  Remote nested composites with pre hooks (`rnest`): pre and post order match.

## Ruled out

- Local `runs.pre` is not run on GitHub (only repository actions get pre); the remote form is used instead.
- INPUT_* naming, local GITHUB_STATE forms and post-if forms were covered by YG/XL (yg.md, xl.md) and not repeated.
