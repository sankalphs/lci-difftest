# WD: workflow commands and file commands (lci 5b2d0a9)

Area: exact parsing of `::` commands and file commands (GITHUB_OUTPUT/ENV/STATE/PATH), compared by what later
steps see (outputs, env, PATH, outcome). lci `0.0.0-dev+5b2d0a9` on Windows and WSL Ubuntu-26.04.
XJ, XH, YM, O and YG covered most of the parser on this build; WD aimed at the gaps.
lci line numbers are from `D:\Coding\lci` main `a3405dea` (the bugs are still there); the tested build is 5b2d0a9.
Runner references were read from actions/runner main (`src/Runner.Worker/FileCommandManager.cs`, `ActionCommandManager.cs`).

## 1. `::add-path::` with empty data adds an empty PATH entry and passes; GitHub fails the step ("Value cannot be null. (Parameter 'path')")

- OS: both. Severity: medium. On Linux an empty PATH entry means the current directory, so after the step a bare
  command name runs a file from the workspace (planted `./wdlocal` ran in lci, `not-found` on GitHub).
- lci version: 0.0.0-dev+5b2d0a9.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47978402253): the step fails with
  `##[error]Unable to process command '::add-path::' successfully.` and
  `##[error]Value cannot be null. (Parameter 'path')` (AddPathCommandExtension, ActionCommandManager.cs:481:
  `ArgUtil.NotNullOrEmpty(command.Data, "path")`). PATH gets no entry: `empty_entries=0`, `wdlocal=not-found`.
- Actual (lci): outcome `success` on both OSes. Linux: PATH starts with one empty entry (`:` at the front; the
  marker counts it twice, `empty_entries=2`), and `wdlocal=local-tool-ran`. The Windows leg shows only the outcome
  diff; the marker shows no empty entry there (`empty_entries=0` on both sides).
- Minimal workflow (`fixtures/wd-min-addpath-empty`; repo has an executable `wdlocal` script):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    env:
      ACTIONS_ALLOW_UNSECURE_COMMANDS: 'true'
    steps:
      - uses: actions/checkout@v4
      - id: ap
        continue-on-error: true
        run: echo "::add-path::"
      - if: always()
        run: |
          echo "DIFF::outcome=${{ steps.ap.outcome }}"
          echo "DIFF::wdlocal=$(wdlocal 2>/dev/null || echo not-found)"
```

- Repro: `python harness/difftest.py all wd-min-addpath-empty` (or `lci run --json` in a clone of `fx/wd-min-addpath-empty`).
- `::add-path::   ` (spaces only) passes on both and adds the `   ` entry: matches.
- Likely cause: internal/runner/output.go:406 (main `a3405dea`) appends `c.data()` to `o.addPath` with no empty check.
- Duplicate check (sankalphs/lci and Sathvikar01/lci: `add-path`, `add-path empty`, `empty PATH entry`, `set-env`):
  none. #99 (missing annotations) and #124/#330 (other PATH cases) differ.

## 2. (low) GITHUB_PATH / `::add-path::` duplicates: GitHub drops an earlier entry that is equal by culture (NFC vs NFD, soft hyphen, ZWSP, ZWJ); lci compares bytes

- OS: both. Severity: low.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47978426687): GITHUB_PATH lines
  `/wdq/café` (NFC) then `/wdq/café` (NFD, `e`+U+0301) give one PATH entry, the NFD one.
- Actual (lci): both entries, `["/wdq/cafe\u0301", "/wdq/caf\u00e9"]`.
- The runner removes an earlier PrependPath entry with `string.Equals(x, line, StringComparison.CurrentCulture)`
  (FileCommandManager.cs:152, ActionCommandManager.cs:489). A linguistic compare treats canonically equal strings and strings
  that differ only in ignorable characters as equal. wd-fc1 (run 47978037383, `pathdup`) shows the same for
  `Ä`/`A`+U+0308, U+00AD, U+200B, U+200D, for GITHUB_PATH and for `::add-path::`. Not equal on either side: ligature
  `ﬁ` vs `fi`, full-width `Ｇ` vs `G`, case (`Hh` vs `hH`).
- Minimal workflow (`fixtures/wd-min-pathculture`):

```yaml
on: push
jobs:
  t:
    runs-on: ubuntu-latest
    steps:
      - shell: python
        run: |
          import os
          with open(os.environ['GITHUB_PATH'], 'a', encoding='utf-8') as f:
              f.write('/wdq/caf\u00e9\n/wdq/cafe\u0301\n')
      - shell: python
        run: |
          import os, json
          print('DIFF::wdq=' + json.dumps([p for p in os.environ['PATH'].split(os.pathsep) if '/wdq/' in p]))
```

- Repro: `python harness/difftest.py all wd-min-pathculture`.
- Likely cause: `legRun.addPath` (internal/runner/step.go:644, main `a3405dea`) compares with `==`.
- Duplicate check (both repos: `GITHUB_PATH duplicate`, `add-path`, `CurrentCulture`, `normalization PATH`): no match.
  #124 (prepend duplicate when PATH from GITHUB_ENV starts with the entry) is a different case.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wd-fc1 | 5 diffs: finding 2 (x2), finding 1 (outcome), GITHUB_PATH dir (#243 comment), `NODE_OPTIONſ` (#239 comment) | same 5 | 47978037383 |
| wd-fc2 | 3 diffs: `Path` key case (ruled out, host env) | MATCH | 47978044373 |
| wd-fc3 | exit-code noise only (`[3]` vs `[3, 1]`, command errors) | same | 47987241238 |
| wd-min-addpath-empty | 1 diff (finding 1) | 3 diffs (finding 1) | 47978402253 |
| wd-min-pathculture | 1 diff (finding 2) | 1 diff (finding 2) | 47978426687 |
| wd-min-pathdir | 1 diff (#243 comment) | 1 diff (#243 comment) | 47987235539 |

## Comment candidates

- **#243** (summary dir): the same `read` closure (internal/runner/step.go:522-533) also fails the step when
  GITHUB_PATH is a directory. GitHub passes (AddPathFileCommand checks `File.Exists`, FileCommandManager.cs:136), run 47987235539
  (`fixtures/wd-min-pathdir`: `rm -f "$GITHUB_PATH"; mkdir "$GITHUB_PATH"`; GitHub `success`, lci `failure`, both
  OSes). For GITHUB_ENV, GITHUB_OUTPUT and GITHUB_STATE as a directory (also with files inside) GitHub fails the step
  too: these match. Related on the fork: Sathvikar01/lci#282 (missing workflow command files fail a step).
- **#239** (unicode case fold): `blockedEnv` (internal/runner/step.go:634) uses `strings.EqualFold`, so a GITHUB_ENV
  line `NODE_OPTIONſ=wd-d` (U+017F long s) is refused as NODE_OPTIONS in lci; GitHub's OrdinalIgnoreCase does not
  fold `ſ` and sets `NODE_OPTIONſ` (run 47978037383, `cmds`, both OSes).

## Notes

- Planted bugs: `wd-fc1/app` cuts a `1.2.3=beta` tool version at `=` and a test fails (red on both, same values); the
  tool dir comes from a CRLF GITHUB_PATH line (found on both).
- The first `all` of run 2 hung in `publish` for 40 min (no git output; a retry with `GIT_TERMINAL_PROMPT=0`
  published at once). The other stages were then run without a second publish.

## Checked and matching

GitHub values are from the ubuntu-latest legs; lci gave the same on both OSes unless noted.

- `::set-output` data: `%0D` -> CR, lowercase `%0d` kept, `%0D%0A` -> CRLF, `%3A`/`%2C` kept, `%25250A` -> `%250A`,
  leading spaces and trailing spaces/tab kept.
- `name` property: `p%3acolon`/`p%2ccomma` (lowercase) kept as written; `p%250A` -> `p%0A`. Not compared (the marker
  key cannot hold `:`, `,` or CR): `p%3Acolon`, `p%2Ccomma`, `p%0Dcr`, legacy `l%3Bsemi`.
- Legacy form: `name=l_plain;` value `v%25` -> `v%`; `name=l2;name=` -> output `l2` set; `name=l3;name` -> `l3` set;
  `##[set-env name=WD_L1;]legacy%3Benv` -> `legacy;env`; `##[add-path]/wdl/p%5Dq` -> `/wdl/p]q`.
- `::SET-ENV`, `::Add-Path`, leading spaces before `::set-env`, relative `::add-path::wdrel`, `name=wd_u3,name=WD_U3`
  (last wins): all applied on both.
- `::set-env` (wd-fc1 `cmds`): empty data (`""`), `a%0Ab%0D%0Ac` -> `a
b
c`, `x%3Ay%2Cz` kept, names
  `WD%3ASE4` -> `WD:SE4` and `WD%2CSE5` -> `WD,SE5`; `node_options` blocked on both; `::add-path::` with `%0A`,
  `%3B`/`%2C`/`%25`: same PATH head.
- `::set-env` and GITHUB_ENV on runner names: only `CI`, `HOME` (set-env only tested) and `ImageOS` take the user value;
  GITHUB_SHA, GITHUB_REF_NAME, GITHUB_JOB, RUNNER_OS, RUNNER_TEMP, RUNNER_ARCH, GITHUB_ACTIONS, GITHUB_EVENT_NAME,
  GITHUB_ENV, GITHUB_OUTPUT keep the runner value in the process; `${{ env.X }}` shows `wd_fake` for all; same on lci.
- `::set-env name=PATH::` with GITHUB_PATH before and after: same PATH head. `Path` on Windows: same values (key
  spelling ruled out below).
- Order in one step: interleaved `::add-path::` and GITHUB_PATH lines give the same head; `::set-env` vs GITHUB_ENV:
  file wins on both.
- GITHUB_PATH `~/wdh1`, `$HOME/wdh2`, `%TEMP%\wdh3`, `${HOME}/wdh4` stay literal; `/usr/bin/` and `/usr/bin` are both
  kept (Windows: `C:\Windows\System32\` and `C:\Windows\system32`).
- Linux: `chmod 000` on GITHUB_ENV, GITHUB_OUTPUT, GITHUB_PATH: step fails, nothing applies; a dangling symlink as
  GITHUB_ENV: success; a symlink to a dir as GITHUB_OUTPUT: failure. A symlink to a file as GITHUB_ENV (both OSes):
  read through (`from_target`).
- GITHUB_ENV, GITHUB_OUTPUT, GITHUB_STATE replaced by a directory (empty or with files): step fails on both;
  `::set-output` in that step still applies.
- Per-step file paths differ on both. A write into the previous step's GITHUB_ENV/OUTPUT/PATH, and a detached child
  that writes 3 s after its step ends: lost on both.
- Step `timeout-minutes: 1` killed while it sleeps: outcome `failure`; outputs `a` (file) and `b` (command), env from
  GITHUB_ENV and `::set-env`, PATH from both forms all apply on both.
- A step that exits 3 after commands and file writes: applied. A step with refused commands (`::set-env::`, `name=`,
  `::set-output::`) still applies its later valid commands. Composite inner `::add-path::`/`::set-env` with the
  unsecure flag from the job env: applied.

## Ruled out

- `::set-env name=Path::...` on Windows: GitHub keeps the key `Path`, lci gives `PATH`. The harness starts lci from
  Git Bash, whose env has `PATH` upper case; same ruling as xh.md (`rmix`). The PATH value and order match.
- `wd-fc3` exit codes `GitHub=[3] lci=[3, 1]`: the refused-command step; harness noise (d.md:155), outcomes match.
