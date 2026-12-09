# Findings uv (psf/black and oven-sh/setup-bun shims, current tags)

lci 5b2d0a9 (installed, both hosts). Tags: psf/black `26.12.0` (= branch `stable`, commit d90b5233), oven-sh/setup-bun
`v2` = v2.2.0 (`0c5077e`). Host bun 1.4.5 (`1.4.5+a7733435c`) = latest bun release.
Driver: `python findings/uv_tool.py run <fixture>` (private LCI_TOOL_CACHE `%TEMP%\uv-tc` and `/tmp/uv-tc`).
Findings 1-3 are confirmed on GitHub and lci and still in the source of main 4e2d132b (read, not run). Item 4 is an
unconfirmed candidate (no GitHub evidence readable by API).

## 1. setup-bun shim reads a multi-line `bun-version` as a list (the last line selects bun); setup-bun v2 reads the whole text and fails the step (false green)

- OS: both. lci 5b2d0a9; same code on main 4e2d132b.
- Minimal fixture: `fixtures/uv-min-bunmulti` (branch `fx/uv-min-bunmulti`). GitHub run
  https://github.com/sankalphs/lci-difftest/actions/runs/48251094781 (jobs .../job/148121396518 ubuntu,
  .../job/148121396197 windows).
- Workflow:

```yaml
      - id: multi
        continue-on-error: true
        uses: oven-sh/setup-bun@v2
        with:
          no-cache: true
          bun-version: |
            1.4.x
            1.4.5
      - id: single                     # control: matches
        continue-on-error: true
        uses: oven-sh/setup-bun@v2
        with: {bun-version: '1.4.5', no-cache: true}
      - if: always()
        shell: bash
        run: |
          echo "DIFF::o_multi=${{ steps.multi.outcome }}"
          echo "DIFF::multi_version=${{ steps.multi.outputs.bun-version }}"
```

- Expected (GitHub, both OSes): setup-bun `index.ts` passes `getInput("bun-version")` (the whole trimmed text) to
  `getSemverDownloadUrl`. It is not a strict version, no tag equals it, and compare-versions `satisfies` throws:
  `##[error]Error: Invalid argument not valid semver ('1.4.x\n1.4.5' received)`. `o_multi=failure`, `multi_version=`.
  The same for `1.4.5\n1.4.5` (overview fixture `uv-bun`, leg `multi2`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48245901462).
- Actual (lci, both hosts): the step passes, `o_multi=success`, `multi_version=1.4.5`, only a note `bun-version lists
  2 versions; the last (1.4.5) selects the tool and each earlier one is checked against it`.
- Repro: `python findings/uv_tool.py run uv-min-bunmulti` (or `lci run --json` in a clone of `fx/uv-min-bunmulti`).
- Likely cause: `requestFrom` (`internal/shims/setup.go:478-487` on main, `:378-388` on 5b2d0a9) splits every tool's
  version input by lines (the list rule of setup-node/setup-python; ADR 0041 does not state it for bun). setup-bun has
  no list form. On main the #352 check
  (`bunRequestError`, `setup.go:749-753`) runs only on the last line, so the earlier lines are never checked.
- Severity: low (a multi-line `bun-version` is rare; the result is a false green).
- Duplicate check: "bun-version multi-line", "bun-version lines", "setup-bun multiline" on sankalphs/lci and
  Sathvikar01/lci: none. Related: #352 (closed; grammar of one request, incl. `#` comment lines in version files).

## 2. psf/black shim: workflow commands in black's output are not run (`::add-mask::`, `::warning::`); the action echoes the output, so GitHub runs them

- OS: both. lci 5b2d0a9; same on main (`shimHost.Log` -> `stepOutput.Line`).
- Minimal fixture: `fixtures/uv-min-blackcmd`. GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48251320996
  (jobs .../job/148122140909 ubuntu, .../job/148122141405 windows).
- `cmd/cmdout.py` (unformatted last line, so `--check --diff` prints the string lines as diff context):

```python
TEMPLATE = """
::warning title=uvblack::black-output-command
::add-mask::uvmaskprobe42
"""
y  =  1
```

```yaml
      - id: cmd
        continue-on-error: true
        uses: psf/black@26.12.0
        with: {src: cmd/cmdout.py}
      - run: echo "DIFF::maskprobe=uvmaskprobe42"
```

- Expected (GitHub, both OSes): the action's composite step captures black's output and prints it with
  `echo "${out}"` (`action.yml`), so the runner reads each line as a possible command (leading blanks are trimmed).
  The context line ` ::warning title=uvblack::...` becomes a warning annotation (title `uvblack`, message
  `black-output-command`; check-run annotations API), the ` ::add-mask::` line is consumed, and the later step prints
  `DIFF::maskprobe=***`.
- Actual (lci, both hosts): the lines are logged as text (`lci logs black.yml/black --step 3`), no annotation, no
  mask: `DIFF::maskprobe=uvmaskprobe42`. `python findings/o_annot_cmp.py uv-min-blackcmd`: only GitHub has the warning.
- Repro: `python findings/uv_tool.py run uv-min-blackcmd`.
- Likely cause: shims log tool output with `shimHost.Log` (`internal/runner/shim.go:68` main) -> `stepOutput.Line`
  (`internal/runner/output.go:571` main, `:293` on 5b2d0a9), which masks and writes the line but never calls
  `stepOutput.command`. Other shims that log a tool's output (setup-python `pip-install`, setup-go, ...) may have the
  same gap: their actions run tools with @actions/exec, whose stdout the runner also reads for commands (not tested).
- Severity: low (needs `::` at the start of a line that black prints; a mask that GitHub applies is missing locally).
- Duplicate check: "shim output workflow command", "black annotation" on both repos: none. #99 is runner-made
  annotations, not commands in shim output.

## 3. (low, Windows) psf/black shim runs black without `PYTHONIOENCODING=utf-8`: non-ASCII file names become U+FFFD and black's emoji become `\U0001f4a5` escapes in the log

- OS: windows. lci 5b2d0a9; same on main (`black.go` passes no extra env).
- Minimal fixture: `fixtures/uv-min-blackenc`, GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/48252052814
  (job .../job/148124579528 windows: `would reformat enc\café.py`, `Oh no! 💥 💔 💥`). Also step `enc` of `uv-black`
  (job https://github.com/sankalphs/lci-difftest/actions/runs/48246056020/job/148104694417).

```yaml
      - id: enc
        continue-on-error: true
        uses: psf/black@26.12.0
        with: {src: enc/café.py}     # unformatted, holds "naïve ✓ 日本"
```

- Expected (GitHub windows): `would reformat D:\a\...\enc\café.py`, `Oh no! 💥 💔 💥` (the composite step sets
  `pythonioencoding: utf-8`; Windows env names are case-insensitive, so Python writes UTF-8).
- Actual (lci Windows, `lci logs black.yml/black --leg 1 --step 3` in the `uv-min-blackenc` clone): `would reformat enc\caf�.py`,
  `Oh no! \U0001f4a5 \U0001f494 \U0001f4a5`. Python writes its piped stderr in the ANSI code page (1252) with
  `backslashreplace`; lci decodes UTF-8. The diff lines (`-s  =  "naïve ✓ 日本"`) are fine (black writes them in the
  file encoding). Linux matches (UTF-8 locale). Outcome is the same (failure on both).
- Not #144 (tested, `fixtures/uv-min-blackenc2`, run https://github.com/sankalphs/lci-difftest/actions/runs/48252857904,
  job .../job/148127270313 windows): a piped `python -c 'print(sys.stdout.encoding)'` in a run step gives `cp1252` on
  GitHub Windows and in lci (`pipe_enc` matches). The same black step with step `env: {PYTHONIOENCODING: utf-8}` prints
  `would reformat enc\café.py` and `Oh no! 💥 💔 💥` in lci too. So the only cause is the env var that the shim drops.
- Repro: `python findings/uv_tool.py run uv-min-blackenc2`, then `lci logs black.yml/black --leg 1 --step 4` (and
  `--step 5`) in the Windows clone. lci log excerpts: `findings/out_uv_5.log`.
- Likely cause: `internal/shims/black.go` runs `python -m black` with `extra` nil (`c.Host.Run(ctx, exe, args, nil,
  log)`); the action's composite step env `pythonioencoding: utf-8` is not set.
- Severity: low (log text only; no outcome change seen; `black --code` with `日本` still passed).
- Duplicate check: "PYTHONIOENCODING", "black encoding" on both repos: none. #144 (console code page) is a
  different cause (see above).

## Unconfirmed candidate 4. (low) psf/black shim writes no job summary; the action appends black's output to `GITHUB_STEP_SUMMARY` by default (`summary: true`)

- OS: both. lci 5b2d0a9; same on main (`black.go` has no summary code). Not in ADR 0082.
- Evidence: action `26.12.0` `action.yml` lines 81-86: `if [ "${INPUT_SUMMARY}" == "true" ]` it writes
  `` ```python ``, the output and `` ``` `` to `$GITHUB_STEP_SUMMARY`; the default is `true`. In lci the black step has no
  step summary (`result.json` step `summary` is empty for every black step), and `summary: false` (step `sumoff` of `uv-black`) gives no note either (the input is read nowhere).
- GitHub side: the summary text cannot be read with the API (VA note: `summary_raw` 404, not in the page HTML), so this
  is shown from the action source only (not seen on a rendered page). Run with the default `summary`:
  https://github.com/sankalphs/lci-difftest/actions/runs/48246056020.
- Severity: low (summary page only). Not counted as a finding: the brief needs GitHub evidence. The orchestrator may
  file it with finding 2/3 as "black shim output handling" or drop it.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| uv-bun | diffs: known (#352 invalid, #351/#352 `.tool-versions` bundler line, ADR 0069 sha/registries) + finding 1 | same + `outputs and PATH` failed on host `bunx` missing (env) | https://github.com/sankalphs/lci-difftest/actions/runs/48245901462 |
| uv-black | diffs: #602 outputs, ADR 0082 (shapin, ppreq, ppnone), finding 2 (maskprobe) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48246056020 |
| uv-min-bunmulti | finding 1 | finding 1 | https://github.com/sankalphs/lci-difftest/actions/runs/48251094781 |
| uv-min-blackcmd | finding 2 | finding 2 | https://github.com/sankalphs/lci-difftest/actions/runs/48251320996 |
| uv-bun-inst | MATCH | `bunx_rc` 127 (host env) | https://github.com/sankalphs/lci-difftest/actions/runs/48251771093 |
| uv-min-blackenc | finding 3 (log only; markers match) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48252052814 |
| uv-min-blackenc2 | finding 3 split from #144 (markers match; log differs only without the env var) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48252857904 |

## Comment candidates

- **#354** (setup-bun registries/registry-url): besides no `bunfig.toml`, invalid `registries` pass in lci where
  setup-bun v2 fails the step: `registries: not a url` (GitHub: uncaught `Invalid URL in registry configuration`,
  step failure) and two global registries (`##[error]Error: You can't have more than one global registry.`). lci: note
  `registries is not applied`, success. Run 48245901462 (jobs 148104180447 ubuntu, 148104180664 windows), legs `regbad`,
  `regtwo`; `bunfig_reg` GitHub `yes` / lci `no`. ADR 0069 lists `registries` as not applied (a gap); the false green
  on invalid input may be worth a check.
- **#55** (ADR 0082, psf/black `use_pyproject` not applied; yn_c55.md already added the missing-pyproject case): the gap
  also gives a false red. `[tool.black] required-version = "24"` + `use_pyproject: true`: GitHub installs
  `black~=24.0` and passes; lci installs 26.12.0 and black itself fails (required-version mismatch) (`ppreq`, run
  48246056020 jobs 148104694162 ubuntu / 148104694225 windows; both OSes).
- **#320** (shims ignore the action ref): `psf/black@1b2427a2b785cc4aac97c19bb4b9a0de063f9547  # 24.10.0` (a SHA pin
  of a release tag, common for pinned actions) installs black 24.10.0 on GitHub (the action reads `describe-name` from
  `.git_archival.txt`; an exact tag commit counts as the tag). lci installs the latest (26.12.0), so `--check
  --required-version 24` fails only in lci (`shapin`, run 48246056020 jobs 148104694259 / 148104694417). ADR 0082 says
  "another ref gets the latest", so it is documented; the action treats an exact-tag commit as the tag.

## Notes

- `findings/out_uv_1.log`: the Windows legs of the first run failed on a driver bug (my `uv_tool.py` built the env
  after clearing it, so `git` was not found). `out_uv_2.log` holds the Windows reruns; the Linux legs and GitHub runs in
  `out_uv_1.log` are valid. `out_uv_5.log` holds lci step-log excerpts (findings 1-3), since the clones are deleted.
- Task items not run, and why: `bun-download-url` and `registry-url` + `scope` (#354, closed; ADR 0069 note);
  `.bun-version` and `package.json` `packageManager`/`engines.bun` (covered by yl.md and #351/#352, all closed and
  fixed on main); `cache-hit` (ADR 0041/0086 design, yl.md); black with no python on PATH (GitHub images always have
  python3; a step `PATH` override also changes the runner's bash lookup); black `@main`/branch refs (GitHub builds
  black from the checkout).
- Windows legs run with no `...\WindowsApps` entry on PATH: on 5b2d0a9 the black shim looks up `python3` first and
  gets the Microsoft Store stub, so every Windows black step fails (#369, closed, fixed on main by c515ebe1). The driver
  removes the entry only from the lci process env; it also removes `CLAUDECODE`/`CLAUDE_*` (bun agent output, yl.md).
- Job env sets `PIP_CACHE_DIR`, `BLACK_CACHE_DIR`, `BUN_INSTALL_CACHE_DIR` under `$RUNNER_TEMP` (no home writes). The
  driver listed `~/.bun`, `~/.bunfig.toml`, `~/.npmrc`, `~/.cache/black`, `%LOCALAPPDATA%\black`,
  `%LOCALAPPDATA%\pip\Cache` (Windows) and `~/.bun ~/.bunfig.toml ~/.npmrc ~/.cache/black ~/.cache/pip` (WSL) before
  and after each local run: no new or changed entries in any run.
- No GitHub caches were made on `fx/uv-*` (every pinned setup-bun step has `no-cache: true`; latest/canary do not cache).
- `steps.<black>.outputs.is_formatted/same_count`: GitHub `false`/`1` for `@26.12.0`, lci empty = #602.

## Checked and matching

- psf/black@26.12.0, both OSes (outcomes): default `src`/`options` on the whole tree (failure, 123), formatted file,
  unformatted (1), syntax error (123), `--line-length 100` vs default, `--verbose`, unknown option (2), quoted paths
  with spaces (single and double quotes), several paths, glob `ok/*.py` (no expansion, 2), missing path, `jupyter: true`
  with a notebook, notebook without jupyter, `version` exact / `~=24.0` / `>=24,<25` / `>= 24, < 25` (each checked with
  `--required-version 24`), invalid version (pip fails), `summary: false`, `black_args: --code` with `% & ^ | < > * ? $HOME
  ~ \\` (argument round trip intact, same output) and with non-ASCII text, `@stable`, `[tool.black]` line-length /
  target-version py311 / invalid py399, `version` + `use_pyproject` (both fail).
- black after `setup-python 3.12`: black runs on Python 3.12.11 in lci Windows and on GitHub; `--target-version py312`.
- setup-bun@v2, both OSes: `latest`, `canary` (outcome; version differs by ADR 0069 alias design), `1.4`, `1.4.x`,
  `^1.4.0`, `1` (compare-versions pads missing parts with `x`, so `1.4` is 1.4.x, not 1.4.0), `.tool-versions` with a
  `nodejs` line, `bun-version` + a missing `bun-version-file` (file not read on both), outputs `bun-version`,
  `bun-revision`, `bun-path` set, `bun --version` on PATH; `bun install --frozen-lockfile` with a `file:` dependency,
  stale lockfile (planted, fails), `bun test` with a planted failing test (fails) — Windows and Linux.

## Ruled out

- `o_invalid` (`notaversion`) passes in lci: #352 (closed, fixed on main by `bunRequestError`).
- `o_tvbundler` (`.tool-versions` with `bundler 2.5.0` before `bun 1.4.5`; setup-bun regex reads `dler 2.5.0` and
  fails): passes on 5b2d0a9; main reads with the action regex (`bunToolVersionsRE`, commit 3c2efb32, #351/#352).
- `o_sha` (`bun-version: a7733435c`): GitHub v2 fails (`not valid semver`); lci records the `version:oven-sh/setup-bun`
  gap `failure:version-mismatch` and the step passes without `--strict`: ADR 0069 (commit SHA rule).
- `bunfig_reg`, `regbad`, `regtwo`: ADR 0069 (`registries` not applied); see comment candidate on #354.
- `bunx_rc` 127 on WSL: the clean harness PATH has `bun` in `~/.local/bin` but no `bunx` (host). setup-bun makes a
  `bunx` link next to its bun; the shim uses the host bun (ADR 0069).
- `o_shapin`, `o_ppreq`, `o_ppnone`: ADR 0082 (see comment candidates). `good_is_formatted/same_count`: #602.
- `python -m black, 26.12.0` vs `black, 26.12.0` in `--version` output: the shim runs `python -m black` (cosmetic).
- Exit codes: GitHub lists black's 1/2/123; lci shim failures have no process exit code (harness ignores -1). Outcomes match.
