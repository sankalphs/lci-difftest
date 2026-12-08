# WZ: actions/github-script (v7, v8) and the @actions/core surface it exposes

lci 0.0.0-dev+5b2d0a9 (Windows host and WSL Ubuntu-26.04). `.lci.yml` `remote_actions: true`, `--parallel 1`.
Already covered elsewhere (not repeated): github-script v7 push context, result-encoding json/string basics,
`require('./x')`, glob/io/exec basics, annotations (ZX); real @actions/core inputs/outputs/env/path/secret/state/
summary write/isDebug/toPlatformPath (WI); github-script tag/dispatch context (XQ); empty default token (ZD).

## 1. (low) A skipped run: step without id does not take a `__run` name: later run steps get a lower GITHUB_ACTION / github.action than on GitHub

- OS: both. Severity: low (wrong `github.action` / `GITHUB_ACTION` / github-script `context.action` value).
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48027900637 (and the 3 sibling runs of wz-gs2),
  minimal: https://github.com/sankalphs/lci-difftest/actions/runs/48028286718 (wz-min-runnum: `skipped` a1
  GitHub `__run_2|__run_2`, lci `__run|__run`; `afterfail` b2 after a run step skipped by a failure: GitHub `__run_4`,
  lci `__run_3`).
- Expected (GitHub): every run: step without id takes the next `__run` name at plan time, also when it is skipped
  (`if: false`, or skipped after a failure). Steps: skipped run, run → `__run_2`; then skipped run, named run →
  `__run_4`; `id: myid` → `myid`; run → `__run_5`.
- Actual (lci, both hosts): `__run`, `__run_2`, `__run_3` (only the run steps that execute are counted). Action calls
  are already counted when skipped (`__actions_github-script_3` after a skipped v7 call: matches).
- Minimal workflow:

```yaml
on: push
jobs:
  skipped:
    runs-on: ubuntu-latest
    steps:
      - if: false
        run: echo never
      - run: echo "DIFF::a1=$GITHUB_ACTION|${{ github.action }}"   # GitHub __run_2|__run_2, lci __run|__run
```

- Repro: `python harness/difftest.py all wz-min-runnum` (job `skipped` and job `afterfail`).
- Likely cause (line numbers from main eb984809; the same code is in 5b2d0a9 at step.go:305/leg.go:395, still present on
  main): `internal/runner/step.go:312` calls `lr.actionName(s.ID)` (which does `lr.runs++`) only when a run
  step executes; `internal/runner/leg.go:399` `usedAction` (deferred in `step()` for every step) skips run steps
  (`s.Uses == ""`). The run counter should move in `usedAction` too, for every run step without id.
- Duplicate check: "__run skipped", "GITHUB_ACTION skipped", "github.action numbering", "__run_2" on sankalphs/lci and
  Sathvikar01/lci: no match. #33 (local action is `__run_N`) and #347 (1000+ unnamed steps) are related, not the same.

## 2. (low) Repository action calls that differ only in case (Actions/GitHub-Script, actions/github-script) count as two names; GitHub numbers them as one action

- OS: both. Severity: low.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48027900637 job `casename`; minimal
  https://github.com/sankalphs/lci-difftest/actions/runs/48028286718 job `usescase` (c2 GitHub
  `__actions_github-script_2`, lci `__actions_github-script`, both hosts).
- Expected (GitHub): first call `uses: Actions/GitHub-Script@v8` → `__Actions_GitHub-Script` (case as written), the
  second call `uses: actions/github-script@v8` → `__actions_github-script_2` (the counter ignores case).
- Actual (lci, both hosts): `__Actions_GitHub-Script`, then `__actions_github-script` (no suffix).
- Minimal workflow:

```yaml
steps:
  - uses: Actions/GitHub-Script@v8
    with: {github-token: x, script: "console.log(process.env.GITHUB_ACTION)"}
  - uses: actions/github-script@v8
    with: {github-token: x, script: "console.log(process.env.GITHUB_ACTION)"}  # GitHub __actions_github-script_2
```

- Repro: `python harness/difftest.py all wz-min-runnum` (job `usescase`).
- Likely cause (main eb984809, same code in 5b2d0a9, still present on main): `internal/runner/leg.go:371-373` `nextAction` / `:410` `usedAction` key `lr.uses` by the case-kept
  `actionBase(s.Uses)`; key the counter by `strings.ToLower(base)` and keep the case only in the returned name.
- Duplicate check: "github.action case", "GITHUB_ACTION case" on both repos: no match.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wz-gs (first try) | lci config.workflow_invalid (my YAML error in results.yml; GitHub ran the 3 other files: #49) | same |
| wz-gs2 (names, inputs, results, req) | F1, F2; exit-code lists (harness noise) | F1, F2; exit-code lists |
| wz-disp (push) | MATCH | MATCH |
| wz-min-runnum | F1 (a1, b2), F2 (c2) | F1, F2 |
| wz-gs3 (outputs, composite) | step outputs key order (#65), composite inner github.action (#33) | same |
| wz-gs4 (reserved env names on a node action step) | context.actor (comment #58 known), runId (my marker held the run id) | same |
| wz-disp--wzd1 (dispatch s/b/n/c) | payload.inputs key order only (comment #65) | same |
| wz-disp--wzd2 (dispatch, no inputs) | payload.inputs key order only (comment #65) | same |

## Comment candidates

- **#65** (X.* order; this is the event file, not an `X.*` filter, and not ADR 0117 fromJSON/toJSON order): the workflow_dispatch event file has `inputs` with sorted keys in lci; GitHub keeps the
  declaration order (`case, s, b, n, c`), also for inputs not given. github-script `Object.keys(context.payload.inputs)`,
  `JSON.stringify(context.payload.inputs)` and a returned `payload.inputs` (`steps.d.outputs.result`) differ.
  Runs https://github.com/sankalphs/lci-difftest/actions/runs/48028461344 (wzd1), 48028461156 (wzd2); both hosts;
  values and types (all strings) match. Fixture wz-disp, cases findings/wz_cases_disp.json via harness/q_dispatch.py.

## Notes

- Branch `fx/wz-gs` holds the broken first try (invalid results.yml); its folder was renamed to `fixtures/wz-gs2`.
- Not compared: step-summary rendering (GitHub run page against the lci report; only the file hash inside the step),
  `startGroup`/`endGroup` log output, `io` helpers beyond ZX, `getState`/`setSecret` (WI matched them).

- WSL keeps a second actions-cache copy for `Actions/GitHub-Script@v8` (`~/.cache/lci/actions/Actions/GitHub-Script`,
  2.1 MB) next to `actions/github-script` (case-sensitive file system; Windows folds both into one). Only a cache
  duplicate, not a behavior diff.

## Checked and matching

wz-gs2, GitHub runs 48027900637, 48027900542, 48027900555, 48027900597, both hosts, github-script v8 (node 24):

- `context.*` on v8: eventName, ref, sha, workflow, job, action (id), runAttempt (`undefined` on both), runNumber/runId integers, apiUrl/serverUrl/graphqlUrl, repo, issue, push
  payload keys, head_commit message, repository name/full_name/owner. `GITHUB_ACTION_REPOSITORY`/`REF`
  (`actions/github-script`/`v8`; with `Actions/GitHub-Script@v8` the case as written).
- The action's node dir is not on PATH (`execdir_in_path` false on both). RUNNER_TEMP, RUNNER_TOOL_CACHE, file-command
  vars set; GITHUB_ACTION_PATH, RUNNER_DEBUG, ACTIONS_STEP_DEBUG states match.
- `INPUT_*` key list and default values (`debug` default `${{ runner.debug == '1' }}` = `false`, retries `0`,
  exempt codes, user-agent, empty base-url/previews). Explicit `''` for result-encoding/user-agent/retries/
  exempt codes/previews/base-url: passed as `""` (step succeeds, UA falls back to octokit). `debug: ''` and
  `debug: ${{ '' }}` fail the step (getBooleanInput) on both. Step `env: INPUT_RESULT-ENCODING`/`INPUT_USER-AGENT` are
  overridden by the action defaults, `INPUT_WZ_EXTRA` from env stays. `debug: 'TRUE'` true; `Result-Encoding:` key
  case reaches `INPUT_RESULT-ENCODING`.
- Octokit defaults without network: baseUrl, user-agent first token, mediaType previews, `request.retries` (undefined,
  then 3), endpoint URL and accept header with `base-url`/`previews`/`user-agent`/`retries`.
- Results: string encoding of an object, a string with `\n`, U+2028/2029/0085, `\r\n` (json and string encodings, read
  back through env and `fromJSON`), NaN/-0/Map/function/lone surrogate/Infinity in json, Symbol/array in string,
  `undefined`/`null`, a 20 KB result; BigInt (step fails, no result); `result-encoding: JSON` (fails after the script:
  `setOutput`/`exportVariable` from the script are kept on both).
- Exit paths: `process.exit(7)` (output written before is kept), `process.exitCode = 3` (result kept), a throw in
  `setTimeout`, a late unhandled rejection, `github-token: ''`, `setFailed` with `,:\n%25` (later output kept), a
  thrown multi-line custom Error, a rejected plain string: outcomes, outputs and annotations (o_annot_cmp) match.
- Planted red job (`throw` after `notice` with title/file/line/col, `warning` with `%0A` text): job failure,
  `if: failure()` step, 3 annotations match.
- require: bare package from a committed workspace `node_modules`, `require('./lib/a.js')`, `__original_require__`
  of a relative path (MODULE_NOT_FOUND on both) and of `path`, `import('./lib/m.mjs')` (ERR_MODULE_NOT_FOUND on both),
  `import()` of a file URL, both again after `process.chdir('lib')`; cwd is the workspace although
  `defaults.run.working-directory: lib`.
- `glob.hashFiles` equals `${{ hashFiles() }}` for 3 pattern sets; `core.summary` builders (heading, table, code
  block, list, details, link, separator, quote) give the same file (length and sha256); `exec.getExecOutput` and
  `ignoreReturnCode` exit code 128.
- Unnamed action numbering across v7/v8 refs and skipped action calls (`__actions_github-script_3`, `_4`).

wz-gs3, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48028600888, both hosts:

- Outputs from the script: `setOutput('result')` then a return value (the return wins), `Mixed-Case` read as
  `mixed-case` and `MIXED-CASE`, a name set twice (last wins), `a b` read as `outputs['a b']` (key `ab` in toJSON on
  both), empty value.
- A script that awaits a never-settled promise: node exits 0, step success, output written before it kept, no
  `result`. A 3 s await under `timeout-minutes: 1`.
- github-script inside a local composite: `result-encoding: ${{ inputs.encoding }}`, `${{ inputs.code }}` spliced into
  `script`, step `env:` inside the composite, the INPUT_* list, composite outputs from the inner step, a thrown error
  inside the composite under `continue-on-error` (outcome failure, conclusion success, no result).

wz-gs4, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48028778545, both hosts:

- Step `env:` on a github-script step with GITHUB_SHA/REF/WORKFLOW/JOB/ACTION/ACTION_REPOSITORY/WORKSPACE/
  EVENT_NAME/EVENT_PATH/API_URL/SERVER_URL/RUN_ID, RUNNER_TEMP/OS, GITHUB_ACTIONS: the runner values win in the node
  process and in `context.*`; `CI: 'false'` wins over the runner value. Same for a run step. GITHUB_REF,
  GITHUB_EVENT_NAME, GITHUB_ACTION through GITHUB_ENV: runner values win; CI through GITHUB_ENV wins.

## Ruled out

- wz-gs3: `toJSON(steps.o.outputs)` keys sorted in lci, set order on GitHub: #65. github-script inside a composite sees
  the inner step id (`g`, `__actions_github-script`); GitHub gives the composite step id (`c2`, `c`): #33.
- wz-gs4: step `env: GITHUB_ACTOR` shows through in lci (`context.actor` = user value); GitHub keeps the runner
  value. lci sets no GITHUB_ACTOR without a `--hosted` token (ADR 0085), so the user value is not replaced: the #58
  comment ("unset runner vars user-settable") covers it. The runId marker differs by design (own run id).
- Exit-code list diffs for failed node actions (`lci=[7, 3, 1, ...]`, GitHub `[]`): harness noise (i.md).
- Missing "Node.js 20 is deprecated" warnings for github-script@v7 and checkout@v4: runner-made annotation, #99 (#62
  closed).
- First wz-gs run: `script: return {a: 1}` is invalid YAML (my error); lci stops the whole run, GitHub runs the other
  workflows: #49.
