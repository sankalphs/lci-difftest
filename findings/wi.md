# WI: how JavaScript (node) actions run

lci `0.0.0-dev+5b2d0a9` on Windows 11 and WSL Ubuntu 26.04, against GitHub-hosted runners.
Fixtures vendor a bundled `@actions/core@1.11.1` (esbuild, one CJS file) at `fixtures/wi-core/.github/actions/vendor/core.js`.
The YG fixtures used a hand-written stub of the toolkit; WI uses the real one.

## 1. `uses: .\path\to\action` (backslash prefix) runs as a local action; GitHub refuses the workflow file (false green)

- OS: both. lci `0.0.0-dev+5b2d0a9`; same code on main `a3405dea`.
- Minimal workflow (`fixtures/wi-min-bsuses/.github/workflows/bs.yml`; `.github/actions/pa` is a node24 action):

  ```yaml
  name: bs
  on: push
  jobs:
    bs:
      strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
      runs-on: ${{ matrix.os }}
      steps:
        - uses: actions/checkout@v5
        - uses: '.\.github\actions\pa'
        - shell: bash
          run: echo "DIFF::bs.after=1"
  ```
- Expected (GitHub): the run fails with no jobs, annotation `Invalid workflow file: .github/workflows/r-bslash.yml#L1`
  `` the `uses' attribute must be a path, a Docker image, or owner/repo@ref ``.
  https://github.com/sankalphs/lci-difftest/actions/runs/47993235070 (wi-paths `r-bslash.yml`);
  minimal: https://github.com/sankalphs/lci-difftest/actions/runs/47993626586 (`bs.yml`, 0 jobs, annotation `Invalid workflow file: .github/workflows/bs.yml#L1`, same message).
- Actual (lci, Windows and Linux): both legs run, the action step succeeds (the action prints `DIFF::pa.<GITHUB_ACTION>.dir=pa`), `ok: true`.
- Repro: `git clone -b fx/wi-min-bsuses https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`,
  or `python harness/difftest.py all wi-min-bsuses`.
- Likely cause: `internal/planner/steps.go:115` (also `internal/runner/leg.go:389`, `internal/remote/remote.go:113`,
  `internal/doctor/tools.go:69`) accept the `.\` prefix as a local action. GitHub accepts only `./` (and
  `docker://`, `owner/repo@ref`) and refuses the file at load.
- Severity: medium (false green: a file GitHub cannot run passes the lci gate).
- Duplicates: none found (`backslash uses`, `uses .\`, `uses attribute must be a path`; sankalphs/lci and Sathvikar01/lci).

## 2. Linux: a backslash inside a local `uses: ./...` path is read as `/`; GitHub fails the step (false green)

- OS: linux (on Windows GitHub accepts it too, so it matches there).
- Minimal workflow (`fixtures/wi-min-bsuses/.github/workflows/mixed.yml`): as above with `uses: './.github\actions/pa'`.
- Expected (GitHub): `ubuntu-latest` fails the step (the directory `.github\actions` does not exist; the backslash is
  a file name character on Linux), the job fails. `windows-latest` succeeds.
  https://github.com/sankalphs/lci-difftest/actions/runs/47993236863 (wi-paths `r-mixed.yml`, `o.mixed=failure` on
  Linux with `continue-on-error`);
  minimal: https://github.com/sankalphs/lci-difftest/actions/runs/47993628706 (`mixed (ubuntu-latest)` failure:
  `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '/home/runner/work/lci-difftest/lci-difftest/.github\actions/pa'`).
- Actual (lci on WSL): the step succeeds (`o.mixed=success`; minimal: job success, `DIFF::mixed.after=1`), job green.
- Likely cause: `internal/workflow/action.go:96` `strings.ReplaceAll(uses, "\\", "/")` for every OS. GitHub's Linux
  runner keeps the backslash as is.
- Severity: low-medium (false green on Linux legs; only for paths written with a backslash).
- Duplicates: none found. Related: #63 (GITHUB_ACTION_PATH of a local action is cleaned; same function `workflow/action.go:96` path.Clean), #378 (uses: forms GitHub runs).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wi-core | MATCH (111 markers; exit-code noise only; annotations MATCH 8/8) | MATCH (same) |
| wi-node | node12/16/20 run on their own major (#62, fixed after 5b2d0a9); stdin kind (#61, fixed after 5b2d0a9) | same |
| wi-proc | `GITHUB_ACTION` of a node action inside a composite (#33 comment) | same |
| wi-min-bsuses | `bs.yml` only in lci (#1); `pa.__self` vs unset (#130, no step id) | `bs.yml` only in lci (#1); `mixed` failure vs success (#2); #130 |
| wi-paths | `.\` uses (#1); symlinked action dir fails (host `core.symlinks`, Ruled out) | `.\` uses (#1); `./a\b` uses (#2) |

## Comment candidates

- **#33** (part B: inside a composite, `github.action` is the inner step id): the same holds for a node action
  inside a composite, and an inner node step without `id` gets no `GITHUB_ACTION` at all. GitHub gives every inner
  step the name of the top-level workflow step. `wi-proc`, job `comp`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47992955880:
  outer step `id: c1` → inner node action `id: a` gets `GITHUB_ACTION=c1` on GitHub, `a` in lci; inner node action
  without id gets `c1` on GitHub, unset in lci. Outer step without id → `__self` on GitHub for both inner steps; lci
  `a` and unset. Both hosts. Root as #33 (and #130 for the unset case).

## Notes

- GitHub (run 47992275149, 2026-12-08) runs node12, node16, node20 and node24 local actions all on node 24, on both
  OSes. `ACTIONS_ALLOW_USE_UNSECURE_NODE_VERSION: 'true'` (job env, step env, `GITHUB_ENV`) and
  `FORCE_JAVASCRIPT_ACTIONS_TO_NODE24: 'true'|'false'` change nothing. This confirms ADR 0043 on current main
  (`34d6a5a6`, the #62 fix: lci ignores both variables).
- WSL leg of wi-paths failed once (harness ERROR, no lci output); rerun with `difftest.py linux` gave the results above.
  The wi-min-bsuses run was cut by a session restart after both local legs; `gh` + `compare` were rerun on the same sha.
- GitHub gives a node action stdin that is a pipe (Linux `fifo`, Windows fstat `other`); a read gets EOF at once.

## Checked and matching

wi-core, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47992268614, both hosts, real `@actions/core`:

- `getInput` trim and `trimWhitespace: false`; `required: true` with an empty value (step fails); a declared required
  input not given (`INPUT_REQ` set to `""`, no failure); `getBooleanInput` `True`, ` TRUE `, `yes` (fails), `""`
  (fails); `getMultilineInput` with blank and indented lines, with and without trim.
- `setOutput` with number, float, boolean, object, array, null, undefined, `""`, `a\nb`, `x\n`, `a\r\nb`, `a\rb`,
  `x\r`, `\n`, `p\n\nq`, `\nlead`, `k=v`, non-ASCII. Expression reads: `== 42`, `== '42'`, `== true` (false),
  `== 'true'`, `== 1.5`, `> 9`, `fromJSON(...).a[1]`, `fromJSON(...).b == null`.
- `exportVariable` with number, object, multi-line, trailing LF, CR, empty, null (and in-process `process.env`).
- `addPath` (next step's first PATH entry, in-process PATH). `setSecret` single-line and multi-line (each line masked),
  and the masked output in a later step (`***`).
- `setFailed` then `process.exit(0)` (success), `setFailed` alone (failure, `exitCode` 1).
- File-command files are empty at step start (`GITHUB_OUTPUT`, `GITHUB_ENV`, `GITHUB_PATH`, `GITHUB_STATE`,
  `GITHUB_STEP_SUMMARY`) after a run step wrote the summary.
- `core.summary.write()` and `write({overwrite: true})`, file content after each.
- `isDebug()` false, `RUNNER_DEBUG` unset. `getIDToken()` error text
  (`Unable to get ACTIONS_ID_TOKEN_REQUEST_URL env variable`). `toPlatformPath`/`toWin32Path`/`toPosixPath`,
  `core.platform` flags.
- `saveState` with number, object, `a\nb`, `a\rb`, read by `getState` in post.
- `notice`/`warning(Error)`/`error` with `title`, `file`, `startLine`, `endLine`, `startColumn` (annotations MATCH;
  `o_annot_cmp.py` showed GitHub 0 for the Linux job, but the API has the same 8 annotations: harness timing).
- Outputs and `GITHUB_ENV` written in a `process.on('exit')` handler are kept. `core.group`.
- A node action whose `outputs.<id>.value` is set (a composite-only key): ignored on both (`""`, no key);
  `value: ${{ steps.x.outputs.y }}` loads on both.
- A planted job (`getBooleanInput('yes')`) fails on both; `if: always()` step runs.

wi-proc, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47992955880, both hosts:

- A node action leaves a background child (attached with `stdio: 'ignore'` + `unref`, and `detached`): it is still
  alive 5 s later in a later step on both.
- `::set-output::` vs `GITHUB_OUTPUT` and `::save-state::` vs `GITHUB_STATE` for one name, in both orders: the file
  wins on both (`from-file`).
- A node action (and a run step) that writes then deletes `GITHUB_OUTPUT`/`GITHUB_ENV`/`GITHUB_PATH`/`GITHUB_STATE`/
  `GITHUB_STEP_SUMMARY`: step success, nothing applied. Truncated `GITHUB_OUTPUT`: success, no output.
  `GITHUB_OUTPUT` or `GITHUB_ENV` that holds only `\r\n\r\n`: on Linux the step fails, on Windows it succeeds
  (GitHub and lci the same on each OS).
- Composite output mapped from an inner node action output (`out-in-comp-one`). Inner node action env: the
  composite step `env:` (`WI_COMP_ENV=comp`) and the outer workflow step `env:` (`WI_STEP_ENV=step` under `c1`) reach
  it; an inner step without them sees neither (`unset`). `INPUT_*` inside the composite: only the inner `with:` keys.

wi-paths, GitHub runs 47993237012 (paths.yml), 47993236843, 47993236781 (r-*.yml), both hosts unless noted:

- Local `uses:` forms: `./.github/actions/pa/` (trailing slash), `./.github//actions/pa`, `./.github/actions/./pa`,
  `./.github/actions/pa/../pa`, `./.github/actions/pa/.` succeed; `./.github/actions/PA` succeeds on Windows and
  fails on Linux; `./.github/actions/pa/action.yml` (a file), `./.github/actions/pa@main` and `./` (no action.yml at
  the root) fail the step. A symlinked action dir works on Linux.
- After `setup-node` 18.17.1 the `node` on PATH is 18 and a node24 action still runs on node 24.

## Ruled out

- wi-paths `o.sym` on Windows (GitHub success, lci failure): host Git for Windows has `core.symlinks=false` in
  `C:/Program Files/Git/etc/gitconfig`, so the harness clone holds the link as a text file. Host git config; see the
  #69 comment (XU).
- #1/#2 history: the `.\` prefix and the `\`→`/` rewrite date from the first planner commit (`c54b49f0`); no ADR
  documents them.
- Not retested here (covered elsewhere): `.mjs`/`.cjs`/`type: module` main, argv, cwd, exit paths (YG); unknown
  `using`, `action.yml` + `action.yaml`, branding, unknown keys, `deprecationMessage` (XL); `github.token` input
  default (#272); late stdout of a child that holds the pipe (#237); orphans after the run (#73, #74); post-step
  outputs (YS); YAML scalar typing of `with:` values (XR, #284, #260). Not tested: `core.setCommandEcho`.
- The #61 and #62 fixes were not run on a main build; only the source on `a3405dea` was read.

- wi-node `*.node12/16/20.major`: lci 5b2d0a9 runs `node12`/`node16`/`node20` actions on their own major; GitHub runs
  them on 24. Filed as #62, fixed on main in `34d6a5a6` (after the build under test). Not a new finding.
- wi-node `stdin.kind`: lci 5b2d0a9 gives the null device (`chardev`), GitHub a pipe. #61, fixed on main in
  `f0aef299` (`closedPipe` in `internal/executor/local.go`, used for every process, node actions too). Read result
  (`eof`) matches.
- `failing exit codes GitHub=[] lci=[1,...]`: GitHub logs no `Process completed with exit code` for node actions
  (harness noise, as in YG).
