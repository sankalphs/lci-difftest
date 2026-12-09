# UQ findings: shim input/output sets per pinned tag (checkout, setup-*, setup-uv, setup-bun, black)

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL lci at the same commit 5b2d0a9. Main read at 4e2d132b for "still on main".

Method:
- Shims at 5b2d0a9 (`internal/shims/shims.go:141-153`): actions/checkout, setup-node, setup-python, setup-go,
  setup-java, astral-sh/setup-uv, oven-sh/setup-bun, actions/cache (+restore, +save), upload/download-artifact
  (done by UM: #588, #589), psf/black. The shims gate rules only by major (`actionMajor`); no shim reads the
  minor or patch of the tag. On main 4e2d132b only the artifact shims have `actionAtLeast`.
- action.yml of every `vX.Y.Z` tag (black: `X.Y.Z`) read with `gh api`; the inputs and outputs added inside a major
  are listed in "Notes". GitHub runs decide each case (the runner passes unknown inputs as `INPUT_*` and
  `setOutput` works for undeclared outputs, so action.yml alone is not proof).
- Each fixture pins the tag just before an input/output was added (and the tag that added it, as control).
  setup-* runs used a private `LCI_TOOL_CACHE` (`findings/uq_tool.py`, seeds copied from the shared caches).
- Classification: ADR 0116 "Not done" says shim versions are not tracked in general, but #458 (per-tag upload
  rules) was fixed as a bug and #588/#589 were filed for the same class, so these are new bugs. Each finding leads
  with the case inside a major the shim models; older-major (v3, setup-bun v1) cases follow.
- Status: done. 21 fixtures (20 ran), 8 findings, each confirmed on a `uq-min-*` fixture.

## 1. checkout shim sets `ref`/`commit` outputs on tags before v4.2.0, and `--isolate` applies `sparse-checkout` on tags before v3.5.3

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (`checkout.go:118,215` set `commit` and `ref` for every tag).
- Tags: `ref`/`commit` outputs came in v4.2.0 (action.yml + source); v3.x and v4.0.0-v4.1.7 set no output.
  `sparse-checkout`/`sparse-checkout-cone-mode` came in v3.5.3.
- GitHub (fixture `uq-co`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239407704, jobs
  .../job/148082472346 ubuntu, .../job/148082472599 windows): `@v4.1.7`, `@v3.6.0`, `@v3.0.0` give `ref` and `commit`
  empty; `@v4.2.0` sets both (control, match).
- Actual (lci, both OSes): all four tags set both outputs (markers `c417_ref`, `c417_commit`, `c360_*`, `c300_*`:
  GitHub '' / lci set).
- GitHub (fixture `uq-coiso`, `--isolate`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239413908,
  jobs .../job/148082492907 ubuntu, .../job/148082493171 windows): `@v3.5.2` with `sparse-checkout: src` +
  `sparse-checkout-cone-mode: false` warns `Unexpected input(s) 'sparse-checkout', 'sparse-checkout-cone-mode'` and
  checks out the full tree (`other/b.txt` present). lci (both OSes): sparse tree, `other/b.txt` missing
  (`s352_other` y vs n). `@v3.5.3` (control) matches.
- Repro: `python findings/uq_tool.py run uq-co uq-coiso` (no tool cache needed; plain harness also works).
- Minimal fixture `uq-min-co` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242110670: `c417` ref/commit set, `other_v3.5.2` n; v4.2.0 and v3.5.3 controls match.
  Repro: `python findings/uq_tool.py run uq-min-co`.

```yaml
    steps:
      - id: c417
        uses: actions/checkout@v4.1.7     # no outputs before v4.2.0
      - shell: bash
        env: {R: "${{ steps.c417.outputs.ref }}", C: "${{ steps.c417.outputs.commit }}"}
        run: echo "ref=${R:+set} commit=${C:+set}"   # GitHub: both empty; lci: both set
# with lci run --isolate:
      - uses: actions/checkout@v3.5.2     # no sparse-checkout before v3.5.3
        with: {sparse-checkout: src, sparse-checkout-cone-mode: false}
      - run: test -f other/b.txt          # GitHub passes; lci fails
```

- Severity: low (an `if: steps.co.outputs.commit != ''` or a later step that reads the outputs takes another branch;
  the sparse case changes the file set under `--isolate` only).
- Duplicates: #67 (ref output value for a SHA ref, not tags), #121 (fetch-tags per major), #452/#453 (sparse
  values, not tags). Sathvikar01/lci: none (searched "checkout commit output", "Unexpected input").

## 2. setup-python shim reads `update-environment` on `@v4.0.0`, `check-latest` on `@v4.0.0`-`@v4.1.x` and `freethreaded` on `@v5.0.0`-`@v5.4.x` (inputs those tags lack)

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (`setup.go:772` reads `update-environment` for every tag;
  `check-latest`/`freethreaded` read with `actionBool` for every tag).
- Tags: `update-environment` came in v4.1.0, `check-latest` in v4.2.0, `freethreaded` in v5.5.0.
- GitHub (fixture `uq-py`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239419782):
  - `ue400` (jobs .../job/148082512683 ubuntu, .../job/148082512512 windows): `@v4.0.0` `update-environment: false`
    warns `Unexpected input(s) 'update-environment'`, still updates PATH and `pythonLocation` (`ue400_loc=set`,
    Linux `ue400_py=3.11`). lci: no PATH or env change (`ue400_loc=''`; Linux runs the host python 3.14).
  - `bools` (jobs .../job/148082512511 ubuntu, .../job/148082512213 windows): `@v4.0.0` and `@v4.1.0`
    `check-latest: maybe`, `@v4.0.0` `update-environment: maybe`, `@v5.0.0` `freethreaded: maybe` warn and pass.
    lci fails each step (`input check-latest "maybe" is not a YAML 1.2 Core Schema boolean ...`). Controls `@v4.2.0`
    `check-latest: maybe` and `@v5.5.0` `freethreaded: maybe` fail on both.
  - `ft540` (jobs .../job/148082512861 ubuntu, .../job/148082512634 windows): `@v5.4.0` `python-version: '3.13'`
    `freethreaded: true` gives the normal build (`python-version` output without `t`, `Py_GIL_DISABLED=0`). lci
    selects the free-threaded build (`3.13.xt`, `Py_GIL_DISABLED=1`).
  - Control `ue410` (`@v4.1.0`, `update-environment: false`) matches.
- Repro: `python findings/uq_tool.py run uq-py`.
- Minimal fixture `uq-min-py` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242118771: `loc_v4.0.0`, `ft_v5.4.0`, `ck` (v4.1.0 failure in lci); v4.1.0/v5.5.0/v4.2.0 controls match.
  Repro: `python findings/uq_tool.py run uq-min-py`.

```yaml
      - uses: actions/setup-python@v4.0.0     # no update-environment before v4.1.0
        with: {python-version: '3.11', update-environment: false}
      - shell: bash
        run: echo "${pythonLocation:+set}"     # GitHub: set; lci: empty
      - id: p
        uses: actions/setup-python@v5.4.0     # no freethreaded before v5.5.0
        with: {python-version: '3.13', freethreaded: true}
      - run: echo "${{ steps.p.outputs.python-version }}"   # GitHub 3.13.x; lci 3.13.xt (free-threaded)
      - continue-on-error: true
        uses: actions/setup-python@v4.1.0     # no check-latest before v4.2.0
        with: {python-version: '3.11', check-latest: maybe}  # GitHub: success; lci: failure
```

- Severity: medium (another interpreter or no PATH change; false red for a value the old tag ignores).
- Duplicates: #487 (pip-version/pip-install per major; same class, other inputs), #361 (empty booleans), #116
  (allow-prereleases rewrite). Sathvikar01/lci#831 (invalid booleans; added the strict read for every tag).

## 3. (low) setup-go shim on `@v3.x`: reads `go-version-file` and sets `go-version` on `@v3.0.0`, and caches by default (`cache-hit=false`) where v3 has no cache or default `false`

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (the version-file input, the `go-version` output and the cache
  default have no tag rule; main gates only `go-download-base-url` by tag, see "Ruled out").
- Tags: v3.0.0 has only `go-version`, `check-latest`, `token` and sets no output; `go-version-file` and the
  `go-version` output came in v3.1.0; `cache` came in v3.2.0 with default `false` (v4.0.0 made it `true`).
- GitHub (fixture `uq-go`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239425448):
  - `vf300` (jobs .../job/148082530819 ubuntu, .../job/148082530816 windows): `@v3.0.0` `go-version-file: go.mod`
    (`go 1.21`) warns `Unexpected input(s) 'go-version-file'`, uses the runner's go (not 1.21) and sets no
    `go-version`. lci: installs go 1.21 (`vf300_is121` n vs y) and sets `go-version` (`vf300_out`).
  - `cache` (jobs .../job/148082530783 ubuntu, .../job/148082531129 windows): `@v3.1.0` `cache: true` (unknown) and
    `@v3.2.0` with no `cache` (default false): no `cache-hit` output. lci: `cache-hit=false` for both (`ch310`,
    `ch320`); without a go.sum lci would also warn `Restore cache failed`.
  - Control `vf310` (`@v3.1.0` `go-version-file`) matches.
- Repro: `python findings/uq_tool.py run uq-go` (private tool cache, seeded with go 1.21.13).
- Minimal fixture `uq-min-go` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242124383: `is121_v3.0.0`, `out_v3.0.0`, `ch320`; v3.1.0 control matches.
  Repro: `python findings/uq_tool.py run uq-min-go`.

```yaml
      - id: g
        uses: actions/setup-go@v3.0.0            # no go-version-file before v3.1.0
        with: {go-version-file: go.mod}          # go.mod: go 1.21
      - run: go env GOVERSION                    # GitHub: the runner's go; lci: go1.21.x
      - id: c
        uses: actions/setup-go@v3.2.0            # cache default false in v3
        with: {go-version: '1.21'}
      - run: echo "${{ steps.c.outputs.cache-hit }}"   # GitHub ''; lci false
```

- Severity: low (v3 only, a whole older major: same class as #50).
- Duplicates: #50 (newer-major rules on older majors, other actions), #53/#40/#117 (go-version-file content),
  #484 (go-download-base-url). Sathvikar01/lci: none.

## 4. setup-java shim applies `set-default: false` on `@v5.0.0`-`@v5.4.x` (JAVA_HOME not set) and reads `java-version-file` on v3 before `@v3.9.0` (GitHub fails)

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (`setup.go:730` `javaBool(c, "set-default", true)` for every tag).
- Tags: `set-default` came in v5.5.0; `java-version-file` in v3.9.0 (before it, `java-version` is required).
- GitHub (fixture `uq-java2`, run https://github.com/sankalphs/lci-difftest/actions/runs/48240638412, jobs
  .../job/148086544020 ubuntu v5.0.0, .../job/148086543933 windows v5.0.0, .../job/148086544087 ubuntu v5.4.0,
  .../job/148086544113 windows v5.4.0): with `JAVA_HOME` set to a sentinel through `GITHUB_ENV` first, `@v5.0.0` and
  `@v5.4.0` `set-default: false` warn `Unexpected input(s) 'set-default'` and set `JAVA_HOME` to the new JDK. lci
  (both OSes): `JAVA_HOME` stays the sentinel (`sd_v5.0.0`, `sd_v5.4.0` jdk vs sentinel). Control `@v5.5.0` keeps the
  sentinel on both.
- GitHub (fixture `uq-java`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239437583, jobs
  .../job/148082571131 ubuntu, .../job/148082571058 windows): `@v3.8.0` with only `java-version-file` fails
  `Input required and not supplied: java-version`. lci passes (`vf380` failure vs success). Control `@v3.9.0`
  matches.
- Repro: `python findings/uq_tool.py run uq-java2 uq-java`.
- Minimal fixture `uq-min-java` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242130483: `home_v5.4.0` jdk vs sentinel; v5.5.0 control matches.
  Repro: `python findings/uq_tool.py run uq-min-java`.

```yaml
      - shell: bash
        run: echo "JAVA_HOME=$RUNNER_TEMP/uq-sentinel" >> "$GITHUB_ENV"
      - uses: actions/setup-java@v5.4.0          # no set-default before v5.5.0
        with: {distribution: temurin, java-version: '21', set-default: false}
      - run: echo "$JAVA_HOME"                    # GitHub: the new JDK; lci: the sentinel
```

- Severity: medium (a later Maven/Gradle step runs another JDK; the v3 case is a false green).
- Duplicates: Sathvikar01/lci#648 (added set-default for every tag), #443 (v6 booleans), #43 (v4 version files).
  None per tag.

## 5. setup-uv shim applies `tool-dir` on `@v3.0.0` and `python-version` on `@v4.0.0`, and sets `uv-path`/`uvx-path` on tags before `@v5.4.0`

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (`setup.go:1106` sets `uv-path` for every tag).
- Tags: `tool-dir`/`tool-bin-dir` came in v3.1.0; `python-version` in v4.1.0; `uv-path`/`uvx-path` outputs in
  v5.4.0; the `python-version` output in v7.2.0.
- GitHub (fixture `uq-uv`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239443562, jobs
  .../job/148082591116 ubuntu `uv`, .../job/148082591029 windows `uv`, .../job/148082591063 ubuntu `outs`,
  .../job/148082591243 windows `outs`):
  - `@v3.0.0` `tool-dir:` warns `Unexpected input(s) 'tool-dir'`, no `UV_TOOL_DIR`; lci exports it (`td300`).
  - `@v4.0.0` `python-version: '3.11'` warns, no `UV_PYTHON`; lci exports `UV_PYTHON=3.11` (`py400` none vs 3.11).
  - `@v5.3.1`: `uv-path`/`uvx-path` empty; lci sets both (`uvpath531`, `uvxpath531`).
  - `@v7.1.6`: `python-version` output empty; lci sets it (`pyout716`; same class as #50 part C, see comment
    candidates).
  - Controls `@v3.1.0`, `@v4.1.0`, `@v5.4.0`, `@v7.2.0` match.
- Repro: `python findings/uq_tool.py run uq-uv`.
- Minimal fixture `uq-min-uv` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242137187: `uvpy_v4.0.0` none vs 3.11, `uvpath` v5.3.1 set; v4.1.0/v5.4.0 controls match.
  Repro: `python findings/uq_tool.py run uq-min-uv`.

```yaml
      - uses: astral-sh/setup-uv@v4.0.0          # no python-version input before v4.1.0
        with: {enable-cache: false, python-version: '3.11'}
      - run: echo "${UV_PYTHON:-none}"            # GitHub: none; lci: 3.11
      - id: u
        uses: astral-sh/setup-uv@v5.3.1          # no uv-path output before v5.4.0
        with: {enable-cache: false}
      - run: echo "${{ steps.u.outputs.uv-path }}"   # GitHub: ''; lci: path
```

- Severity: low-medium (`UV_PYTHON`/`UV_TOOL_DIR` change where uv puts and finds things; outputs low).
- Duplicates: #50 part C (python-version output on v5/v6 majors), #181, #362. Sathvikar01/lci#650, Sathvikar01/lci#651 (added
  the behavior for every tag). None for the inputs or uv-path.

## 6. (low) setup-bun shim on v1 tags sets `bun-path` and reads `bun-version-file` (both v2 only)

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (`setup.go:1149` sets `bun-path` for every tag).
- Tags: v1.x (`src/index.ts@v1.2.2`) sets only `bun-version`, `bun-revision`, `cache-hit` and reads no
  `bun-version-file`; v2.0.1 added both.
- GitHub (fixture `uq-bun`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239449756, jobs
  .../job/148082612608 ubuntu `out`, .../job/148082612544 windows `out`, .../job/148082612305 ubuntu `vfile`,
  .../job/148082612447 windows `vfile`): `@v1.2.2` `bun-path` empty (`bp122`); `bun-version-file: .bun-version`
  (`1.1.0`) warns `Unexpected input(s) 'bun-version-file'` and installs the latest bun. lci: `bun-path` set; the
  version file is read, so lci reports `requested bun 1.1.0 (bun-version-file .bun-version), found 1.4.5` and a
  `version:oven-sh/setup-bun` gap (`failure:version-mismatch`) that GitHub does not have. Control `@v2.0.1` matches.
- Repro: `python findings/uq_tool.py run uq-bun`.
- Minimal fixture `uq-min-bun` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242143217: `bunpath` v1.2.2 set, plus the version-mismatch gap; v2.0.1 matches.
  Repro: `python findings/uq_tool.py run uq-min-bun`.

```yaml
      - id: b
        uses: oven-sh/setup-bun@v1.2.2
        with: {bun-version-file: .bun-version}   # file holds 1.1.0; v1 ignores the input
      - run: echo "${{ steps.b.outputs.bun-path }}"   # GitHub ''; lci path (and a version-mismatch gap)
```

- Severity: low. Same class as #50 (newer-major rule on an older major).
- Duplicates: #351-#354 (v2 inputs), Sathvikar01/lci#194 (bun-revision). None for v1.

## 7. psf/black shim sets none of the `is_formatted`/`change_count`/`same_count`/`failure_count` outputs of `@26.10.0`+, and refuses `version` + `use_pyproject` on tags before `24.4.0`

- OS: both for `use_pyproject` (same error on Windows); outputs confirmed on Linux only, because on Windows the
  black step fails first (#369, Store python stub). lci 5b2d0a9. Still on main
  4e2d132b (black.go sets no outputs; the mutual-exclusion check has no tag rule).
- Tags (action.yml read with `gh api`): `26.10.0` added the four outputs; `use_pyproject` came in `24.4.0`. The shim
  reads tags without a `v`, so `actionMajor` is 0 for every black ref.
- GitHub (fixture `uq-black`, run https://github.com/sankalphs/lci-difftest/actions/runs/48240632160, jobs
  .../job/148086520936 ubuntu `out`, .../job/148086520857 windows `out`, .../job/148086521011 ubuntu `pyproj`,
  .../job/148086520785 windows `pyproj`): `psf/black@26.10.0` `--check` on a formatted file gives
  `is_formatted=false change_count=0 same_count=1 failure_count=0`. lci Linux: all four empty.
  `psf/black@24.1.0` with `version: 24.1.0` + `use_pyproject: true` warns and passes; lci fails `psf/black:
  'with.version' and 'with.use_pyproject' inputs are mutually exclusive` (`pp241` success vs failure). Control
  `@24.4.0` fails on both.
- Repro: `python findings/uq_tool.py run uq-black`.
- Minimal fixture `uq-min-black` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242150491: Linux `outs` empty vs `false/1`; `pp` failure vs success on both OSes; 24.4.0 control matches.
  Repro: `python findings/uq_tool.py run uq-min-black`.

```yaml
      - id: b
        uses: psf/black@26.10.0
        with: {options: "--check", src: "./good"}
      - run: echo "${{ steps.b.outputs.same_count }}"   # GitHub 1; lci ''
```

- Severity: low-medium (a step gated on `is_formatted` never runs in lci).
- Two separable halves: (a) missing outputs of the newest tags, (b) `use_pyproject` read on tags without it.
  Precedents for (a): #444 (setup-java `cache-primary-key` missing, filed and fixed) versus the WX note in the
  brief (setup-go@v7.1.0 outputs missing: ADR 0116 "not done", not filed). The orchestrator may drop (a).
- Duplicates: #369-#371 (black shim), #55. None for outputs or tags.

## 8. setup-node shim: `@v7` gives no `cache-primary-key` output (GitHub sets it with `cache:`), and `@v3.0.0`-`@v3.3.x` set a `node-version` output those tags lack

- OS: both. lci 5b2d0a9. Still on main 4e2d132b (`setup.go:1023` sets `cache-primary-key` only for setup-java
  v5.6.0+; `setup.go:1030` sets `node-version` for every tag).
- Tags: v7.0.0 added the outputs `cache-primary-key` and `cache-matched-key`; v3.4.0 added `node-version`.
- GitHub (fixture `uq-node7b`, run https://github.com/sankalphs/lci-difftest/actions/runs/48241124945, jobs
  .../job/148088167427 ubuntu, .../job/148088167135 windows): `@v7.0.0` `node-version: '24'` `cache: npm` (cache
  miss) gives `cache-primary-key` set, `cache-matched-key` empty, `cache-hit=false`. lci (both OSes):
  `cache-primary-key` empty (`pk7`); the rest match. Control `@v6.0.0` gives no key on both.
- GitHub (fixture `uq-node`, run https://github.com/sankalphs/lci-difftest/actions/runs/48239431009, jobs
  .../job/148082549949 ubuntu, .../job/148082549944 windows): `@v3.3.0` `node-version` output empty; lci sets it
  (`nv330`). Control `@v3.4.0` matches.
- Repro: `python findings/uq_tool.py run uq-node7b uq-node` (private tool cache, seeded with node 24).
- Minimal fixture `uq-min-node` (both OSes), run https://github.com/sankalphs/lci-difftest/actions/runs/48242157320: `pk_v7.0.0` empty vs set; v6.0.0 control matches.
  Repro: `python findings/uq_tool.py run uq-min-node`.

```yaml
      - uses: actions/checkout@v4               # package.json + package-lock.json
      - id: n
        uses: actions/setup-node@v7.0.0
        with: {node-version: '24', cache: npm}
      - run: echo "${{ steps.n.outputs.cache-primary-key }}"   # GitHub: node-cache-<OS>-x64-npm-<hash>; lci: ''
```

- Severity: low-medium for v7 (an `actions/cache/save` step with `key: ${{ steps.n.outputs.cache-primary-key }}`
  fails in lci, as #444 for setup-java); low for the v3 output.
- Two separable halves: (a) the missing v7 output, (b) the v3 `node-version` output. Precedents for (a): #444
  (filed and fixed for setup-java) versus the WX note (setup-go@v7.1.0 outputs: ADR 0116 "not done", not filed).
- Duplicates: #444 (same missing output for setup-java, fixed on main for setup-java only), #583, #485.
  Sathvikar01/lci: none.

## Fixtures

| fixture | GitHub run | windows | linux |
|---|---|---|---|
| uq-co | 48239407704 | 6 diffs (finding 1) | 6 diffs (finding 1) |
| uq-coiso (`--isolate`) | 48239413908 | 3 diffs (finding 1; #121) | 3 diffs (finding 1; #121) |
| uq-py | 48239419782 | 7 diffs (finding 2) | 8 diffs (finding 2) |
| uq-go | 48239425448 | 5 diffs (finding 3; `dl` = #484 fixed on main) | 6 diffs (same) |
| uq-node | 48239431009 | 2 diffs (#142; node output in setup-node notes) | 4 diffs (same) |
| uq-java | 48239437583 | 2 diffs (finding 4; sd550 = host JAVA_HOME) | 2 diffs (finding 4) |
| uq-java2 | 48240638412 | 2 diffs (finding 4) | 2 diffs (finding 4) |
| uq-uv | 48239443562 | 5 diffs (finding 5) | 5 diffs (finding 5) |
| uq-bun | 48239449756 | 1 diff + gap (finding 6) | 1 diff + gap (finding 6) |
| uq-black | 48240632160 | `out` red (#369), `pp241` (finding 7) | 5 diffs (finding 7) |
| uq-node7 | none | YAML error in my fixture (`: 0` in a plain scalar); renamed uq-node7b | same |
| uq-node7b | 48241124945 | 1 diff (finding 8) | 1 diff (finding 8); planted exit 127 = no node on WSL PATH |
| uq-uvnew | 48241133659 | 1 diff (#41) | 1 diff (#41) |
| uq-min-co (`--isolate`) | 48242110670 | 2 diffs (finding 1) | 2 diffs (finding 1) |
| uq-min-py | 48242118771 | 3 diffs (finding 2) | 3 diffs (finding 2) |
| uq-min-go | 48242124383 | 3 diffs (finding 3) | 3 diffs (finding 3) |
| uq-min-java | 48242130483 | 1 diff (finding 4) | 1 diff (finding 4) |
| uq-min-uv | 48242137187 | 2 diffs (finding 5) | 2 diffs (finding 5) |
| uq-min-bun | 48242143217 | 1 diff + gap (finding 6) | 1 diff + gap (finding 6) |
| uq-min-black | 48242150491 | `out` red (#369), `pp` (finding 7) | 2 diffs (finding 7) |
| uq-min-node | 48242157320 | 1 diff (finding 8) | 1 diff (finding 8) |

Run URLs: https://github.com/sankalphs/lci-difftest/actions/runs/<id>. Harness logs: findings/out_uq_1.log (round
1), out_uq_2.log (black, java2, node7), out_uq_3.log (node7b, uvnew), out_uq_4.log (uq-min-*).

## Comment candidates

- **#50** (part C, setup-uv `python-version` output on v5/v6): also on `@v7.0.0`-`@v7.1.x` (the output came in
  v7.2.0). `astral-sh/setup-uv@v7.1.6` gives it empty on GitHub, lci sets it. Fixture uq-uv, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48239443562 (marker `pyout716`). Included in finding 5.
- **#142** (part 2, `mirror:` without the node-versions manifest first): also on `@v4.0.0`-`@v4.3.x`, where
  `mirror` is not an input (it came in v4.4.0) and GitHub ignores it. `setup-node@v4.0.0` `mirror:
  https://uq-bad.invalid/node` `node-version: 22.12.0`: GitHub success (node v22.12.0); lci Linux fails, Windows
  uses the host node 24 with a `version-mismatch` gap. Fixture uq-node, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48239431009 (jobs .../job/148082549993 ubuntu,
  .../job/148082549642 windows). After the #142 fix (manifest first) a version outside the manifest would still
  go to the mirror on these tags.
- **#121** (`fetch-tags` per major): `actions/checkout@v3.6.0` and `@v3.5.3` (no `fetch-tags` input before v3.6.0)
  with `fetch-tags: true` under `--isolate`: GitHub no tags, lci every tag. Main's fix (`actionMajor >= 6` for all
  tags) covers v3 too; v3.5.x should also keep `--no-tags`. Fixture uq-coiso, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48239413908.

## Notes

- Inputs/outputs added inside a major (action.yml per tag):
  - checkout: v3.0.2 `set-safe-directory`, v3.1.0 `github-server-url`, v3.5.3 `sparse-checkout(-cone-mode)`, v3.6.0
    `fetch-tags`, v3.7.0/v4.4.0/v5.1.0/v6.1.0 `allow-unsafe-pr-checkout`, v4.1.0 `filter`, v4.1.3 `ssh-user`,
    v4.2.0 outputs `ref`/`commit`.
  - cache (+restore/+save): v3.2.3 `enableCrossOsArchive`, v3.2.4 `fail-on-cache-miss`, v3.3.0 `lookup-only`; no
    change inside v4/v5/v6.
  - setup-node: v3.4.0 output `node-version`, v4.4.0 `mirror`/`mirror-token`, v6.1.0 removed `always-auth`, v7.0.0
    outputs `cache-primary-key`/`cache-matched-key`, v7.2.0 `allow-alpha`.
  - setup-python: v3.1.1 output `cache-hit`, v4.1.0 `update-environment`, v4.2.0 `check-latest`, v4.6.0
    `allow-prereleases`, v5.5.0 `freethreaded`, v6.1.0 `pip-install`, v7.1.0 `mirror`/`mirror-token`.
  - setup-go: v3.1.0 `go-version-file` + output `go-version`, v3.2.0 `cache` (false) + `cache-dependency-path` +
    output `cache-hit`, v3.3.0 `architecture`, v6.4.0 `go-download-base-url`, v7.1.0 outputs GOARCH...go-bin-path.
  - setup-java: v3.5.0 output `cache-hit`, v3.6.0 `mvn-toolchain-*`, v3.9.0 `java-version-file`, v5.5.0
    `set-default`/`verify-signature*`/`show-download-progress`, v5.6.0 `jdk-file` + output `cache-primary-key`, v6.1.0
    `mvn-server-repository-origins`/`mvn-plugin-repositories`, v6.2.0 `mvn-mirrors`.
  - setup-uv: v3.1.0 `tool-dir`/`tool-bin-dir`, v3.2.0 `prune-cache`, v4.1.0 `python-version`, v5.2.0
    `pyproject-file`/`uv-file`, v5.4.0 `ignore-empty-workdir` + outputs `uv-path`/`uvx-path`, v6.1.0-v6.7.0 more
    inputs, v7.1.0 output `venv`, v7.1.6 `cache-key`, v7.2.0 `python-cache-hit`/`python-version`, v8.1.0
    `no-project`, v8.2.0 `download-from-astral-mirror`/`quiet`, v10.1.0 `python-runtime-id`, v10.3.0 `python-arch`,
    v10.4.0 `require-checksums`.
  - setup-bun: v1.2.0 `no-cache`, v1.2.2 `bun-download-url`, v2.1.0 `registries`, v2.1.1 `token`.
  - black: 22.10.0 `jupyter`, 23.10.1 `summary`, 24.4.0 `use_pyproject`, 25.12.0 `output-file`, 26.10.0 outputs.
- Free commit memory: 4.1-4.9 GB at the start of round 1 (one reading for its 16 lci runs); from round 2 on,
  `uq_tool.py` checks it before each lci run (5.3-7.0 GB, see out_uq_2..4.log). WSL ran normally.
- Not tested: setup-python `allow-prereleases` before v4.6.0 (needs a pre-release interpreter, #116 area);
  setup-go v7.1.0 outputs (WX: ADR 0116, not filed); setup-java `jdk-file` (v5.6.0) and the v6.1/6.2 Maven
  inputs (#114); black `jupyter` before 22.10.0 (old black on new python); setup-node `always-auth` (removed in
  v6.1.0; lci ignores `registry-url`); setup-node `allow-alpha` (v7.2.0); checkout `filter`/`ssh-user` before
  v4.1.0/v4.1.3 (#147, no effect locally).
- Private tool caches: Windows %TEMP%\uq-tc, WSL /var/tmp/uq-tc (849 MB; both deleted at the end). Clones
  (%TEMP%\lci-difftest-work\fx_uq-*, WSL ~/difftest-work/fx_uq-*, 177 MB on WSL) and the Windows lci-slots of
  uq-coiso/uq-min-co deleted; WSL had no lci-slots dir left. GitHub caches of fx/uq-* deleted (4 setup-node npm
  caches).
- Left behind: the fx/uq-* branches (fx/uq-node7 has my YAML error; its fixture folder was renamed uq-node7b);
  shared caches the runs added to (WSL ~/.cache/pip 98 MB and ~/.cache/go-build 655 MB in total, only partly from
  uq-black's pip install and uq-go's `go test`; Windows %LOCALAPPDATA%\go-build likewise); lci run directories in
  the lci state dir.

## Checked and matching

- Controls on every boundary tag (checkout v4.2.0, v3.5.3; setup-python v4.1.0, v4.2.0, v5.5.0; setup-go v3.1.0;
  setup-java v3.9.0, v5.5.0; setup-uv v3.1.0, v4.1.0, v5.4.0, v7.2.0; setup-bun v2.0.1; black 24.4.0).
- cache: every tag GitHub still runs (v3.4+, v4.2+) has the full input set; `cache-primary-key`/`cache-matched-key`
  are set only for `actions/cache/restore` (`cache.go:718`), as the action does.

## Ruled out

- `uq-go` `dl`: `setup-go@v6.3.0` with `go-download-base-url` (input came in v6.4.0): GitHub ignores it and
  installs go1.22.12 (jobs .../job/148082530473 ubuntu, .../job/148082530677 windows of run 48239425448); lci uses
  the bad mirror (Linux fails `lci could not get go 1.22.12 into the tool cache`, Windows host go with a gap). Main
  already fixed it with #484 (`goBaseURL`: `actionBefore(c.Uses, 6, 4)` gives no URL), so not filed.
- `uq-uvnew` `cache_hit` (`setup-uv@v10.4.0` `enable-cache: false`: GitHub no output, lci `false`): #41. The other
  v10 outputs (`cache-key`, `python-cache-hit`, `python-runtime-id`, `venv`, `python-version`) match with
  `enable-cache: false`.
- `uq-node7b` Linux `planted` exit 127 vs 7: no node on the WSL clean PATH (environment).

- `uq-coiso` `t353`/`t360` (`fetch-tags: true` on v3.5.3 and v3.6.0, lci fetches every tag): #121 (fixed on main
  for v4/v5 with the major rule `actionMajor >= 6`). The v3.5.3 case cannot be told apart from v3.6.0 without a tag
  on the fetched commit (no tag pushes made).
- `uq-node` `mirror400`/`mirror440`: lci downloads only from the mirror; GitHub v4.4.0 also passes (node-versions
  manifest first). That is #142 part 2; v4.0.0 (no `mirror` input) gives the same result. See comment candidates.
- `uq-java` `sd550` on Windows: the host JAVA_HOME is already the JDK 25 that lci selects (host environment).
- `uq-black` Windows `out`: black step fails on the Store python stub (#369).
- setup-java `version-mismatch` gaps in `uq-java` (Linux): the WSL host has Temurin 21, not 25 (environment);
  `uq-java2` uses 21 on Linux.
