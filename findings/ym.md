# YM: annotations, problem matchers, log-formatting commands

lci version: `0.0.0-dev+5b2d0a9` (Windows host and WSL Ubuntu-26.04, same build).
Annotation compare helper (multiset, raw GitHub path, step/action of lci): `python findings/ym_annot_cmp.py <fixture>`.
Logs: `findings/out_ym_1.log` (harness, exploratory), `out_ym_2.log` (ym-src annotations),
`out_ym_3.log` (harness, minimal), `out_ym_4.log` (minimal annotations), `out_ym_5.log` / `out_ym_6.log`
(ym-matchsrc2 harness / annotations).

## 1. `::add-matcher::` with a missing or invalid matcher file passes; GitHub fails the step ("Unable to process command")

- OS: both. Severity: medium (false green). Related to #96 (matchers ignored), but #96 says "step and job results
  match"; this case changes the step and job result. The orchestrator may file it as a comment on #96.
- Minimal workflow (`fixtures/ym-min-badmatcher`; `.github/m/bad.json` = `{not json`,
  `.github/m/nopattern.json` = `{"problemMatcher":[{"owner":"np","pattern":[]}]}`):

```yaml
on: push
jobs:
  b:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - uses: actions/checkout@v4
      - id: missing
        continue-on-error: true
        run: echo "::add-matcher::.github/m/nosuch.json"
      - id: badjson
        continue-on-error: true
        run: echo "::add-matcher::.github/m/bad.json"
      - id: nopattern
        continue-on-error: true
        run: echo "::add-matcher::.github/m/nopattern.json"
      - if: always()
        run: |
          echo "DIFF::missing=${{ steps.missing.outcome }}"
          echo "DIFF::badjson=${{ steps.badjson.outcome }}"
          echo "DIFF::nopattern=${{ steps.nopattern.outcome }}"
      - run: echo "::add-matcher::.github/m/nosuch.json"
```

- Reproduce: `python harness/difftest.py all ym-min-badmatcher` (branch `fx/ym-min-badmatcher`).
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47837155663, jobs 146690974519 /
  146690974893): each bad `::add-matcher::` fails its step: `missing=failure`, `badjson=failure`,
  `nopattern=failure`; the last step fails and the job ends `failure`. Log:
  `##[error]Unable to process command '::add-matcher::.github/m/nosuch.json' successfully.` /
  `##[error]Could not find file 'D:\a\lci-difftest\lci-difftest\.github\m\nosuch.json'.`
- Actual (lci, Windows and WSL): all three outcomes `success`, the job is `success`, `lci run` exits 0.
- More cases from `fixtures/ym-matchcmd` (run https://github.com/sankalphs/lci-difftest/actions/runs/47836485463),
  all `failure` on GitHub and `success` in lci:
  - path relative to the step `working-directory` (`::add-matcher::onlysub.json` in `sub/`): GitHub resolves it
    against the workspace (`Could not find file 'D:\a\lci-difftest\lci-difftest\onlysub.json'`);
  - invalid regex `^X (` (`Invalid pattern '^X (' at offset 4. Not enough )'s.`);
  - `loop: true` on a single pattern (`Only the last pattern in a multiline matcher may set 'loop'`);
  - a pattern without `message` (`At least one pattern must set 'message'`);
  - a bad JSON escape (`Bad JSON escape sequence: \d`);
  - a matcher without `owner` (`fixtures/ym-matchsrc2`, run https://github.com/sankalphs/lci-difftest/actions/runs/47838424556:
    `Owner must not be empty`, `noowner=failure` on GitHub, `success` in lci, both hosts).
  Matching cases (no failure on either side): `::add-matcher::` with no path (GitHub warns
  `File path must be specified.`), `::remove-matcher::` with no owner (GitHub warns), `::remove-matcher owner=nosuch::`,
  a valid matcher file. The two GitHub warnings are runner-made annotations (#99).
- Likely cause: `internal/runner/output.go:406` `workflowCommands` has no `add-matcher`, so the line is only logged.
  A fix without a matcher engine: read and validate the file (rooted at the workspace) and call
  `commandFailed` (`output.go:492`) on a missing file, bad JSON or a schema error.
- Duplicate check: `gh issue list --search "add-matcher"` / `"matcher file"` on sankalphs/lci and Sathvikar01/lci:
  only #96 (no failure case); #99 lists command-error annotations, not this step result.

## 2. Annotation `file` under the workspace: lci cleans the path (`./`, `..`, `//`, trailing `/`); GitHub only cuts the workspace prefix, and on Windows turns `\` into `/`

- OS: both (Windows has two more cases). Severity: low (annotation file differs; result.json and GitHub UI disagree).
- Minimal workflow (`fixtures/ym-min-annpath`):

```yaml
on: push
jobs:
  p:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: |
          W="$GITHUB_WORKSPACE"
          echo "::notice file=$W/./src/a.c,line=1::p03"
          echo "::notice file=$W/src/../src/a.c,line=2::p04"
          echo "::notice file=$W/../outside.c,line=3::p05"
          echo "::notice file=$W//src/a.c,line=4::p06"
          echo "::notice file=$W/src/a.c/,line=5::p13"
          echo "::notice file=$W/src/a.c,line=6::p07"
      - run: |
          echo "::notice file=${GITHUB_WORKSPACE}x/a.c,line=7::p08"
          echo "::notice file=$RUNNER_TEMP/t.c,line=8::p11"
          echo "::notice file=a\\b/c.c,line=9::p15"
          echo "::notice file=a\\b\\c.c,line=10::p16"
```

- Reproduce: `python harness/difftest.py all ym-min-annpath`, then `python findings/ym_annot_cmp.py ym-min-annpath`.
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47837120150, check-run annotations of
  jobs 146690856814 (ubuntu) and 146690856225 (windows)) vs actual (lci `result.json`, both hosts):

| case | GitHub path (both OS) | lci file |
|---|---|---|
| p03 `$W/./src/a.c` | `./src/a.c` | `src/a.c` |
| p04 `$W/src/../src/a.c` | `src/../src/a.c` | `src/a.c` |
| p05 `$W/../outside.c` | `../outside.c` | `<workspace>/../outside.c` (absolute, unchanged) |
| p06 `$W//src/a.c` | `/src/a.c` | `src/a.c` |
| p13 `$W/src/a.c/` | `src/a.c/` | `src/a.c` |
| p07 `$W/src/a.c` | `src/a.c` | `src/a.c` (match) |
| p08 `${W}x/a.c` (Windows) | `D:/a/lci-difftest/lci-difftestx/a.c` | `C:\...\fx_ym-min-annpath-...x/a.c` (unchanged) |
| p11 `$RUNNER_TEMP/t.c` (Windows) | `D:/a/_temp/t.c` | `C:\...\lci-2708381232/t.c` (unchanged) |
| p15 `a\b/c.c` (Windows) | `a/b/c.c` | `a\b/c.c` |
| p15 `a\b/c.c` (Linux) | `a\b/c.c` | `a\b/c.c` (match) |
| p16 `a\b\c.c` | `a\b\c.c` | `a\b\c.c` (match) |

  Runner source (actions/runner `src/Runner.Worker/ActionCommandManager.cs:687-700`, `src/Runner.Sdk/Util/IOUtil.cs:282`):
  `MakeRelative(file, workspace)` replaces `/` with the platform separator in both strings, then cuts the
  workspace prefix as text when the next character is a separator (no clean-up of `.`, `..`, `//`). When the result
  differs from the input and is not empty, the runner stores it with `\` replaced by `/`. So on Windows a path that
  holds a `/` always comes back with only `/`, inside the workspace or not. The exact workspace and the workspace
  with a trailing `/` give an empty result, which is skipped (p01/p02 in `ym-src`: unchanged on both sides, match).
- Likely cause: `internal/runner/annotation.go:14` `workspaceRel` uses `filepath.Rel` / `path.Clean`, which clean
  the path, and returns the input unchanged for a `../` result and for paths outside the workspace.
- Duplicate check: "annotation file path", "annotation workspace", "annotation relative path": only Sathvikar01 #826
  (the origin of `workspaceRel`, isolated runs); no issue on path forms.

## 3. A masked value inside annotation properties changes the annotation: the line is dropped, file/title are masked, a mask over `,` splits the properties

- OS: both. Severity: low-medium (wrong annotation location in result.json when a secret value, for example a
  number, appears in a property).
- Minimal workflow (`fixtures/ym-min-annmask`, dummy masks only):

```yaml
on: push
jobs:
  m:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    steps:
      - run: |
          echo "::add-mask::12345"
          echo "::add-mask::secretdir"
          echo "::add-mask::b.txt,line"
      - run: |
          echo "::error file=a.txt,line=12345::mk1"
          echo "::warning file=secretdir/a.c,line=2::mk2"
          echo "::notice file=b.txt,line=4::mk5"
```

- Reproduce: `python harness/difftest.py all ym-min-annmask`, then `python findings/ym_annot_cmp.py ym-min-annmask`.
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47837139185, jobs 146690922003 /
  146690921341): the runner parses the properties from the raw line and masks only the message:
  `mk1` at `a.txt` line 12345; `mk2` at `secretdir/a.c` line 2; `mk5` at `b.txt` line 4.
  In `ym-src` (`mask` job) GitHub also keeps the title unmasked: `::notice title=ttl::mk3` with mask `ttl` gives
  title `ttl`, and `title=x ttl y` gives `x ttl y` (the message `mk4 ttl` is masked to `mk4 ***` on both).
- Actual (lci, Windows and WSL): `mk1` at `a.txt` with no line (`line=***` is not a number); `mk2` at `***/a.c`;
  `mk5` at file `***=4` with no line (the mask covers `b.txt,line`, so the property split breaks); `ym-src`: titles
  `***` and `x *** y`.
- Likely cause: `internal/runner/output.go:358-367` masks the whole command line before it splits it (#365), so the
  mask changes the property text. GitHub splits first; it masks the message. Masking title/file in lci may be a
  deliberate safety choice (GitHub shows the secret there). Request: split the properties and read `line`, `endLine`,
  `col` and `endColumn` from the unmasked text, then mask the text values (message, and title/file if lci keeps that
  choice).
- Duplicate check: "annotation mask", "masked line annotation" on both repos: #32, #236, #308 (other causes);
  Sathvikar01 #365 (legacy commands in annotations, closed) introduced the masked parse. No issue on this effect.

## 4. Annotations of a composite action: GitHub keeps 10 per level for the whole composite step; lci keeps 10 per inner step

- OS: both. Severity: low (lci shows more annotations than GitHub). Related to #203 (other caps).
- Minimal workflow (`fixtures/ym-min-compcap`):

```yaml
# .github/actions/comp/action.yml
name: comp
description: two inner steps, 7 notices each
runs:
  using: composite
  steps:
    - shell: bash
      run: for i in 1 2 3 4 5 6 7; do echo "::notice::a-$i"; done
    - shell: bash
      run: for i in 1 2 3 4 5 6 7; do echo "::notice::b-$i"; done
```

```yaml
on: push
jobs:
  c:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - uses: ./.github/actions/comp
```

- Reproduce: `python harness/difftest.py all ym-min-compcap`, then `python findings/ym_annot_cmp.py ym-min-compcap`.
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47837131138, jobs 146690890875 /
  146690891357): 10 notices: `a-1`..`a-7`, `b-1`..`b-3` (plus the Node 20 runner warning, #62/#99).
- Actual (lci, Windows and WSL): 14 notices, `a-1`..`a-7` and `b-1`..`b-7`, `AnnotationsOmitted` 0.
- A node action's `post` step has its own cap on both sides (`ym-src` `node` job: main 10 of 12 + error, post 6: match).
- Likely cause: `internal/runner/step.go:230` makes a new `stepOutput` per inner step of a composite (`lr.frame != nil`),
  and the cap counter `annCount` lives in `stepOutput` (`annotation.go:131`). The count must be shared by the job
  step that runs the composite. Nested composites were not tested.
- Duplicate check: "annotation limit", "composite annotations" on both repos: #203 (50 per job, 4096 chars),
  Sathvikar01 #70; no composite case.

## 5. (low, Windows) `ACTIONS_ALLOW_UNSECURE_COMMANDS` in another case (`Actions_Allow_Unsecure_Commands`) enables set-env on GitHub Windows; lci refuses

- OS: windows. Severity: low.
- Minimal workflow (`fixtures/ym-min-unseccase`):

```yaml
on: push
jobs:
  u:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    defaults: { run: { shell: bash } }
    env: { Actions_Allow_Unsecure_Commands: 'true' }
    steps:
      - id: s
        continue-on-error: true
        run: echo "::set-env name=U1::lower-key"
      - run: echo "DIFF::u1=${{ steps.s.outcome }}/${U1:-unset}"
```

- Reproduce: `python harness/difftest.py all ym-min-unseccase`.
- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/47837167531): Windows job
  146691017447 `u1=success/lower-key` (the env context is case-insensitive on Windows); Ubuntu job 146691017976
  `u1=failure/unset` (`The set-env command is disabled`). Also `fixtures/ym-matchcmd` `u1` (step-level
  `actions_allow_unsecure_commands`): same split.
- Actual (lci): Windows `u1=failure/unset` (the command is refused); Linux matches.
- Likely cause: `internal/runner/step.go:443` `envTrue` compares the key with `k == name`. The runner
  (`ActionCommandManager.cs:243-255`) reads the env context, which is a case-insensitive `DictionaryContextData` on
  Windows and a `CaseSensitiveDictionaryContextData` elsewhere (`#if OS_WINDOWS`), and parses the value with
  `bool.TryParse`. On Windows lci must ignore the key case.
- Duplicate check: "unsecure commands", "ACTIONS_ALLOW_UNSECURE_COMMANDS case": only Sathvikar01 #467 (Docker steps).

## Comment candidates

- #96: the step-failure part is finding 1 (may be filed as a comment on #96 instead of a new issue).
- #99: the runner warnings `File path must be specified.` (`::add-matcher::` with no path) and
  `Either an owner name or a file path must be specified in ##[remove-matcher] command.` are missing in lci
  (`ym-matchcmd`, run 47836485463). Minor.
- #96 (more GitHub evidence, `fixtures/ym-matchsrc2`, run https://github.com/sankalphs/lci-difftest/actions/runs/47838424556,
  lci 0 annotations on both hosts): a custom matcher fires on a stdout line and on a stderr line alike (`error`
  "from stdout", "from stderr"; GitHub drops the file because `src/out.c` does not exist, path `.github`), and
  `actions/setup-java@v4` registers a matcher that turns a Java stack trace (`Exception in thread "main"
  java.lang.RuntimeException: boom` + `\tat A.main(A.java:3)`) into an `error` "boom". A javac-style line
  (`src/A.java:3: error: ';' expected`) makes no annotation on GitHub.

## Checked and matching

- Annotations from: a composite inner step (message/level), a local node action `main` (cap 10 per level, plus an
  `error` with `file`/`line`/`title`) and its `post` step (own cap), a failing step, a `continue-on-error` step, an
  `if: always()` step after a failure; a step that does not run gives none.
- Shells (Windows and Linux): `pwsh`, `python` (`\r\n` line ends on Windows), `cmd`, `powershell`, bash `printf '...\r\n'`:
  message and title have no trailing `\r` on either side.
- No dedupe on either side: the same annotation twice in one step and again in the next step gives 3 annotations.
- Workspace path forms: the exact workspace and the workspace with a trailing `/` stay as given; `$W/src/a.c`,
  forward-slash workspace on Windows, upper-case (Windows) and lower-case workspace give `src/a.c`; upper-case on
  Linux stays absolute; `src/./a.c` stays; a directory (`$W/src`) gives `src`.
- `ACTIONS_ALLOW_UNSECURE_COMMANDS`: ` True ` (spaces, case of the value) accepted, set through `GITHUB_ENV` in an
  earlier step accepted, step `false` and `1` refused, lower-case key refused on Linux.
- `::add-matcher::` with an empty path, `::remove-matcher::` without owner, `::remove-matcher owner=nosuch::`, a valid
  matcher file: step `success` on both.
- Not rerun, covered by o.md and xj.md "Checked" sections (lci 5b2d0a9): odd property values (`line=0`, `-1`, `abc`,
  reversed ranges, `col` without `line`, `./`, `\`, `../outside`, upper-case keys/names, unknown keys), escapes
  (`%25`, `%0A`, `%2C`, `%3A`), `::ERROR::`, empty messages (#98), stop-commands and resume (#97, #234),
  `::echo::on/off` (#241), group nesting, `::set-env`/`::add-path` with and without `ACTIONS_ALLOW_UNSECURE_COMMANDS`,
  int32 line (#244), caps (#203).

## Ruled out

- "Node.js 20 is deprecated" annotations only on GitHub: GitHub-hosted runner notice (#62, #99).
- `failing exit codes GitHub=[] lci=[1]` on steps failed by a refused set-env: harness noise (d.md:155).
- Matcher annotations (none in lci): #96. setup-python/setup-node/setup-go matchers were covered by o-match (#96);
  not rerun.
- `::group::`/`::endgroup::`/`::debug::` presentation (raw lines in the lci log): presentation only (o.md).

## Not covered

- `::debug::` with an `ACTIONS_STEP_DEBUG` repository secret or variable: it would turn on debug logs for every other
  child's runs in this shared repo, and lci has no debug mode at all (#132). No secret or variable was made.
- Nested composites (finding 4), and matcher `fromPath`/`code`/`severity` (o-match covered loop, fromPath,
  severity on GitHub; lci has no matcher engine, #96).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ym-src | MATCH; annotations: findings 2, 3, 4 (+ Node 20 notice) | MATCH; annotations: findings 2, 3, 4 | 47836478819 |
| ym-matchcmd | 9 diffs (finding 1 x8, finding 5) + exit-code noise | 8 diffs (finding 1) + exit-code noise | 47836485463 |
| ym-min-annpath | MATCH; annotations: finding 2 | MATCH; annotations: finding 2 | 47837120150 |
| ym-min-compcap | MATCH; annotations: finding 4 | MATCH; annotations: finding 4 | 47837131138 |
| ym-min-annmask | MATCH; annotations: finding 3 | MATCH; annotations: finding 3 | 47837139185 |
| ym-min-badmatcher | 5 diffs (finding 1) | 5 diffs (finding 1) | 47837155663 |
| ym-min-unseccase | 1 diff (finding 5) + exit-code noise | exit-code noise only | 47837167531 |
| ym-matchsrc2 | 1 diff (finding 1, no owner); annotations: #96 comment; setup-java version gap (host Java, environment) | 1 diff (finding 1); annotations: #96 comment | 47838424556 |

`fx/ym-matchsrc` was published with a YAML error of mine (no jobs on either side); it is replaced by `ym-matchsrc2`
(not re-published, per the orphan-push rule). Its local folder was renamed.
