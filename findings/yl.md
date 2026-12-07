# Findings yl (language toolchains: Bun shim, .NET, Ruby, PHP)

lci version (both hosts): `lci 0.0.0-dev+5b2d0a9` (Windows), `0.0.0-20261206211229-5b2d0a9df5d2` (WSL).
Host bun 1.4.5 (`1.4.5+a7733435c`) on both hosts = the latest bun release, so `latest`/ranges resolve to the same
version on GitHub and lci. setup-bun `@v2` = v2.2.0 (`0c5077e`), which bundles a patched compare-versions 6.1.1.

Overview fixture: `fixtures/yl-bun` (18 setup-bun cases x 2 OS + a bun test job).
GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47832232219

## 1. setup-bun shim fails the step for a `bun-version-file` that setup-bun only warns about (missing file, no version, invalid JSON)

- OS: both. Severity: medium (false red; with `continue-on-error` the outputs differ).
- Minimal fixture: `fixtures/yl-min-bun-vfile` (branch `fx/yl-min-bun-vfile`). GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47832941949
- Workflow:

```yaml
jobs:
  vfile:
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
        f: [nope/.bun-version, empty/.bun-version, badjson/package.json]
    steps:
      - uses: actions/checkout@v4
      - id: sb
        continue-on-error: true
        uses: oven-sh/setup-bun@v2
        with:
          bun-version-file: ${{ matrix.f }}
      - shell: bash
        run: |
          echo "DIFF::outcome=${{ steps.sb.outcome }}"
          echo "DIFF::bun_version=${{ steps.sb.outputs.bun-version }}"
```

  Files: `empty/.bun-version` is one empty line; `badjson/package.json` is `{ "packageManager": "bun@1.4.5", oops }`;
  `nope/.bun-version` does not exist. No `package.json` in the root.
- Reproduce: `python harness/difftest.py all yl-min-bun-vfile`, or `lci run --json` in a clone of `fx/yl-min-bun-vfile`.
- Expected (GitHub): setup-bun reads the file with `readVersionFromFile` (src/utils.ts). Each problem is a warning,
  then it falls back to `package.json` (silent) and then to `latest`. The step passes with bun 1.4.5 (latest).
  - `##[warning]File /home/runner/work/lci-difftest/lci-difftest/vf/nope/.bun-version not found`
  - `##[warning]Failed to read version from vf/empty/.bun-version` (same text for a `.tool-versions` without a bun line)
  - `##[warning]Failed to read vf/badjson/package.json: Expected double-quoted property name in JSON at position 33 ...`
  - Evidence (overview run): https://github.com/sankalphs/lci-difftest/actions/runs/47832232219/job/146673812726 (missing)
  - The quoted paths (`vf/...`) are from the overview fixture `yl-bun`. In `yl-min-bun-vfile` the same files have no
    `vf/` prefix. The minimal run gives the same outcomes (GitHub `success`, lci `failure`, all 6 legs).
- Actual (lci, Windows and WSL): the shim step fails, `outcome=failure`, no outputs:
  - `##[error]bun-version-file: the version file vf/nope/.bun-version cannot be read: open ...: The system cannot find the path specified.`
  - `##[error]vf/empty/.bun-version has no bun version`, `##[error]vf/tvnobun/.tool-versions has no bun version`
  - `##[error]vf/badjson/package.json: invalid character 'o' looking for beginning of object key string`
- Related, same root: a file with a base name that setup-bun has no reader for (`vf/other/bun.txt` with `1.3.0`):
  setup-bun warns `Failed to read version from vf/other/bun.txt` and installs latest (1.4.5); lci reads the first
  line, warns `requested bun 1.3.0 (bun-version-file vf/other/bun.txt), found 1.4.5` and records a
  `failure:version-mismatch` gap (a `--strict` run fails). setup-bun readers: `package.json`, `.tool-versions`,
  `.bumrc`, `.bun-version` only.
- Likely cause: `internal/shims/setup.go:401-419` (`requestFrom`: a read or parse error of an explicit file input is
  returned as an error; `QuietDefault` only covers the default `package.json`), and `versionfile.go:114-131`
  (`firstLine` for other names, "has no version" error). For bun the explicit file needs the default-file rules
  (warn, then try `package.json`), and only the four base names.
- Duplicate check: searched "bun version file", "bun-version", "setup-bun", "version file missing" on sankalphs/lci and
  Sathvikar01/lci. Close but different: Sathvikar01#290 (package.json pin skipped in strict mode, fixed). Related class,
  other action: sankalphs/lci#51 (setup-node fails on a non-object package.json that setup-node tolerates). None for bun.

## 2. setup-bun shim accepts version requests that setup-bun v2 rejects (`*`, `==1.4.5`, `~>1.4`, `#` comment lines, `packageManager: bun@X+hash`)

- OS: both. Severity: medium (false green: GitHub fails the setup step, lci passes and sets outputs).
- Minimal fixture: `fixtures/yl-min-bun-spec`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47832949499
- Workflow (matrix `c`, one setup-bun step per leg, `continue-on-error: true`, outcome printed as in finding 1):

```yaml
        include:
          - {c: star, v: '*'}
          - {c: eqeq, v: '==1.4.5'}
          - {c: comment, f: 'comment/.bun-version'}   # "# bun pinned for CI\n1.4.5\n"
          - {c: pmhash, f: 'pmhash/package.json'}     # "packageManager": "bun@1.4.5+sha512.0123456789abcdef"
```

- Expected (GitHub), setup-bun resolves with compare-versions (`satisfies`) and the exact tag:
  - `*` -> `##[error]Error: Invalid argument not valid semver ('*' received)` (job 146673812732 in the overview run)
  - `==1.4.5`, `~>1.4` -> `##[error]Error: Invalid operator, expected one of >|>=|=|<=|<|!=`
  - `.bun-version` with a `#` comment line, or `.tool-versions` `bun 1.4.5 # pinned for CI` -> the whole text is the
    range, `##[error]Error: Invalid argument not valid semver ('#' received)`
  - `packageManager: "bun@1.4.5+sha512.…"` -> `validateStrict` accepts the build part, the tag `bun-v1.4.5+sha512.…`
    does not exist: `##[error]Error: Unexpected HTTP response: 404` (job 146673812697)
- Actual (lci, both hosts): the step passes, `bun-version=1.4.5`, `bun-revision=1.4.5+a7733435c`, no warning, no gap.
- Reproduce: `python harness/difftest.py all yl-min-bun-spec`, or `lci run --json` in a clone of `fx/yl-min-bun-spec`.
  The minimal fixture has `*`, `==1.4.5`, the `.bun-version` comment and `pmhash` (GitHub run 47832949499, all
  `failure` on GitHub, `success` on lci). `~>1.4` and the `.tool-versions` comment are only in the overview `yl-bun`
  (legs `tildegt`, `tvcomment`).
- Differs from sankalphs/lci#55: #55 is a request lci cannot read (`MatchUnknown`, only a note). Here lci reads each
  request as valid and matching (`MatchYes`, or it cleans the text first); the action's own grammar refuses it.
- Likely cause: the bun shim matches with the generic node-semver-like `MatchVersion` (`internal/shims/version.go:263`,
  `matchOne` accepts `==`, `~>`, `*`), `firstLine` skips `#` lines and `toolVersions` takes the second field only
  (`versionfile.go:194`, `:221`), and `packageJSONBun` cuts the `+` build (`versionfile.go:187-189`). setup-node has
  its own syntax checks (Sathvikar01#301, #668); bun has none.
- Duplicate check: "setup-bun", "compare-versions", "invalid semver" on both repos: only the setup-node analogues
  (Sathvikar01#301 four components, #668 other tools' syntax, #712 leading zeroes). No bun issue.

## 3. (low) setup-bun shim does not read `no-cache` as a boolean: `no-cache: maybe` passes; GitHub fails

- OS: both. Minimal fixture: `fixtures/yl-min-bun-spec` leg `nocache` (`bun-version: 1.4.5`, `no-cache: maybe`).
- Expected (GitHub): `TypeError: Input does not meet YAML 1.2 "Core Schema" specification: no-cache` (getBooleanInput
  at the top of `src/index.ts`), step fails. https://github.com/sankalphs/lci-difftest/actions/runs/47832232219/job/146673813055
- Actual (lci): step passes, `##[notice]no-cache is not applied`. The same notice also comes for `no-cache: false`
  (the action's default value), because `ignoredInputs` skips only `""` (`internal/shims/setup.go:478`).
- Reproduce: `python harness/difftest.py all yl-min-bun-spec` (leg `spec nocache`), GitHub run 47832949499.
- Duplicate check: "no-cache", "boolean input" on both repos: none for bun. The same class for other shims is fixed
  in Sathvikar01/lci#570 (setup-go cache), #831 (setup-python), #902 (check-latest).

## 4. (low) setup-bun shim: `bun-download-url` output is always empty, and `registry-url`/`scope` are ignored with no note (GitHub writes `bunfig.toml`)

- OS: both. Minimal fixture: `fixtures/yl-min-bun-out`. GitHub run: https://github.com/sankalphs/lci-difftest/actions/runs/47832957224
- Workflow: `oven-sh/setup-bun@v2` with `bun-version: '1.4.5'`, `registry-url: https://registry.example.com/`,
  `scope: '@acme'`; print `steps.sb.outputs.bun-download-url` and whether `bunfig.toml` exists.
- Expected (GitHub): `bun-download-url=https://github.com/oven-sh/bun/releases/download/bun-v1.4.5/bun-linux-x64.zip`
  (`bun-windows-x64.zip` on Windows); `bunfig.toml` is written in the workspace with `[install.scopes."@acme"]`
  `url = "https://registry.example.com/"`, `token = "$BUN_AUTH_TOKEN"`. Job: https://github.com/sankalphs/lci-difftest/actions/runs/47832232219/job/146673813069
- Actual (lci): `bun-download-url` is empty (every case). No `bunfig.toml`, and no note for `registry-url`/`scope`
  (the `registries` input gets "registries is not applied"). A later `bun install` uses the default registry silently.
- Likely cause: `internal/shims/setup.go:847-849` sets only `bun-version`, `bun-path`, `bun-revision`;
  `ignoredInputs["bun"]` (`setup.go:477-481`) has no `registry-url`/`scope` entry.
- Reproduce: `python harness/difftest.py all yl-min-bun-out`, or `lci run --json` in a clone of `fx/yl-min-bun-out`.
- Note: setup-node `registry-url` is "known design" in the BRIEF; the gap here is the missing note and output.
- For the orchestrator: this finding has two parts with separate causes. 4a: the `bun-download-url` output is missing.
  4b: `registry-url`/`scope` are ignored with no note and no `bunfig.toml`. File them as one issue or split them.
- Duplicate check: "registry-url", "download-url", "bunfig", "bun registry" on both repos: #114 (setup-java
  settings.xml, other action), Sathvikar01#571 (setup-go mirror). None for bun.

## Comment candidates

- **#208** (Linux sudo /dev/tty hang): `shivammathur/setup-php@v2` (`remote_actions: true`) runs
  `src/scripts/run.sh`. Its `src/scripts/linux.sh` calls `sudo` (`add_sudo`, `sudo ln -sf /usr/bin/apt-get ...`).
  On WSL (sudo needs a password) the step prints nothing more and stops until
  `##[error]the step timed out after 3 minutes (timeout-minutes)`. The cause is from the source; I did not inspect
  the stopped process. GitHub passes (php 8.3/8.4, `php -l` rc 0/255, tests rc 1). Fixture `yl-rubyphp` job `php`,
  https://github.com/sankalphs/lci-difftest/actions/runs/47832965011/job/146676376143.
  Without a step timeout the leg would hang to the job timeout. lci records no gap (`gaps: []`).
  setup-php on Windows was not run: it installs PHP into `C:\tools\php` and changes the machine outside lci's
  directories (host side effect), so the php job is `ubuntu-latest` only.
- **#96** (problem matchers ignored): the remote `actions/setup-dotnet@v4` registers its `csc` matcher. GitHub
  annotates `CS0168` as a warning (and as an error with `-warnaserror`) and the planted `CS1002`/`CS1525` errors on
  `lib/Calc.cs`. lci makes none of these annotations. All step outcomes and exit codes match. Run
  https://github.com/sankalphs/lci-difftest/actions/runs/47833707655 (`python findings/o_annot_cmp.py yl-dotnet`).

## Unconfirmed observation (no issue to comment on; not a finding)

- Windows: after `yl-dotnet`, `C:\Users\sanka\AppData\Local\Temp\lci-1898748788\yldotnet`
  (`dotnet.exe`, `host/fxr/10.0.15/hostfxr.dll`, 544 KB) was left. This was the `RUNNER_TEMP` of one leg, with the SDK
  installed there by `DOTNET_INSTALL_DIR`. `localWorkspace.Close` (`internal/executor/local.go:263-295`) calls
  `TerminateJobObject` (async, `proctree_windows.go:105-118`) and then `os.RemoveAll(Temp)` at once. Files of
  processes that are still exiting (MSBuild nodes, the compiler server) can stay. I could not reproduce it with 6
  background `node.exe` copies in `RUNNER_TEMP` (3 runs, clean), so it is a timing race at most. I removed the directory.

## Ruled out (environment, design or known)

- **setup-ruby, WSL**: Ubuntu 26.04 is in setup-ruby's `GitHubHostedPlatforms`, so the action uses
  `/opt/hostedtoolcache` (prebuilt rubies embed that prefix): `::error::Error: EACCES: permission denied, mkdir
  '/opt/hostedtoolcache'`. The failure is clear and comes from the action. It needs root (environment).
- **setup-ruby, Windows host**: `::error::Error: Could not find Windows version` (Windows 11 build 26300 is not a
  runner image). The failure is clear and comes from the action (environment). GitHub: ruby 3.3/3.4 installs,
  `bundler-cache` passes, and the planted minitest failure fails `rake test` (run 47832965011).
- **setup-bun `cache-hit`**: GitHub gives `true` for `1.x`/`v1.4.5` on Linux (an earlier leg saved the
  `bun-<sha1(url)>` cache), lci always `false`. This is the setup-* cache-hit design (ADR 0041/0086).
- **setup-bun `bun-version: 1.3.x`** (`old`): GitHub installs 1.3.14. lci warns `requested bun 1.3.x (bun-version),
  found 1.4.5` and records the `version:oven-sh/setup-bun` gap `failure:version-mismatch`. Reported, by design.
- **`bun-path`**: the host bun (`C:\Users\sanka\AppData\Roaming\npm\bun.cmd`, `~/.local/bin/bun`), GitHub `~/.bun/bin/bun`.
  This is the local-tool design. Only "set or empty" was compared.
- **bun test annotations, Windows**: GitHub annotates the failing `expect` (`file=proj\tests\bad.test.ts,line=5`).
  lci Windows has none. Cause: `CLAUDECODE=1` from the agent session that started the harness. lci passes the host
  environment to the steps (ADR 0032), and bun 1.4.5 switches to its quiet agent output when it sees `CLAUDECODE`
  (no `(pass)` lines, no `::error` command). Control in a plain shell with `GITHUB_ACTIONS=true`: with `CLAUDECODE=1`,
  0 `::error` lines; with only `CLAUDECODE` unset, 1. `AI_AGENT` has no effect. This is environment, not lci. On Linux
  (the WSL harness has a clean env), lci and GitHub give the same annotation; only the absolute path differs.
  Note for the BRIEF: Windows harness legs inherit `CLAUDECODE=1`, so tools that detect agents (bun, maybe others)
  print other output there.
- **`tools_on_path` (.NET, Linux)**: GitHub's ubuntu image has `~/.dotnet/tools` on PATH. setup-dotnet does not add it.
  This is the runner image (Windows host PATH has it, so Windows matched).
- **yl-dotnet 9.0.x legs**: my fixture error. `-p:TargetFramework=net9.0` does not restore net9.0 (`Assets file ...
  doesn't have a target for 'net9.0'`). It failed the same way on GitHub and on both lci hosts (MATCH). For 9.0.x,
  only the setup markers (`sdk_major`, `cli_major`, `DOTNET_ROOT`, install dir) and the failing first build were
  compared. Build, test and exit codes were compared on 8.0.x only. Not rerun: a csproj `TargetFramework` from an
  environment variable would fix it.
- Node.js 20 deprecation annotations on GitHub: #99/#62.

## Checked and matching

- setup-bun (shim), both OSes: `bun-version: 1.4.5`, `1.x`, `v1.4.5`; `bun-version-file` with `packageManager: npm@…` +
  `engines.bun` (engines used), `proj/package.json` `packageManager: bun@1.4.5`. `bun-version`, `bun-revision`
  (`1.4.5+a7733435c`) and `bun --version` on PATH all match.
- bun test job, both OSes: `bun test` passing file, failing file (rc 1, step failure), `bun run fail3` (rc 3),
  `bun -e 'process.exit(7)'` (rc 7), `bun run src/sum.ts` (rc 0). Step outcomes match.
- setup-dotnet@v4 (remote, `DOTNET_INSTALL_DIR` under `RUNNER_TEMP`) 8.0.x, both OSes: `dotnet-version` output major,
  `DOTNET_ROOT` set, `dotnet` from the install dir, `dotnet --version`, `dotnet build` with a warning (success),
  `-warnaserror` (rc 1), `-p:DefineConstants=PLANTED` compile error, xUnit with one failing test (rc 1), `--filter`
  passing tests, `dotnet run` exit 9. All markers and step outcomes match.
- Earlier children already cover Maven/Gradle (s), setup-java (b, f, s, t, ze, zm), Deno/Zig/Dart/Beam (zi) and
  setup-dotnet lock files/global.json/format (xt, ze). I did not run them again. Not compared: javac/Maven/Gradle
  error annotations (no earlier `o_annot_cmp.py` run on s-maven/s-gradle; expected #96 if they differ). No JVM
  fixture was run (host memory rule).

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| yl-bun | 79 marker diffs: findings 1-4, plus `old`/`bun-path` design | 81 marker diffs: same, plus `cache_hit` design | 47832232219 |
| yl-min-bun-vfile | finding 1 (3 cases) | finding 1 (3 cases) | 47832941949 |
| yl-min-bun-spec | findings 2, 3 (5 cases) | findings 2, 3 (5 cases) | 47832949499 |
| yl-min-bun-out | finding 4 | finding 4 | 47832957224 |
| yl-rubyphp | setup-ruby fails: host not a runner image (environment) | setup-ruby EACCES `/opt/hostedtoolcache` (environment); setup-php sudo hang until timeout (#208) | 47832965011 |
| yl-dotnet | MATCH (annotations: #96) | 1 diff: `tools_on_path` (runner image) | 47833707655 |

Logs: `findings/out_yl_1.log` … `out_yl_4.log`. The first Windows leg of yl-bun failed to clone (git `http.postBuffer`
1 GB, out of memory). I ran it again with `GIT_CONFIG_*` http.postBuffer=1048576.

## Host side effects

- lci remote action cache, both hosts: `ruby/setup-ruby` (3.5 MB), `shivammathur/setup-php` (1.3 MB), `actions/setup-dotnet`.
- NuGet packages for xUnit / Test SDK in `~/.nuget/packages` (both hosts; shared cache, not removed).
- The .NET SDKs (8.0/9.0) were installed in each leg's `RUNNER_TEMP`. lci removed them at job end. The one 544 KB
  remainder (see Comment candidates) was deleted.
- No tool was added to lci's tool cache. The bun shim uses the host bun; setup-ruby/setup-php installed nothing.
