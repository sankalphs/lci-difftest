# VW findings: setup actions (terraform, opentofu, cmake/ninja, dart, beam)

lci build: 5b2d0a9 (Windows and WSL). Every lci run used a private tool cache
(`LCI_TOOL_CACHE` = `%TEMP%\vw-tc` on Windows, `/tmp/vw-tc` in WSL) via `findings/vw_tool.py`.

Result: 6 fixtures, no new bug. One reproduced diff is the documented ADR 0073 limit (#499 class): comment
candidate on #499 (and #45). One comment candidate on #161.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vw-tf | MATCH (2 fixture/harness diffs) | MATCH (2 fixture/harness diffs) | https://github.com/sankalphs/lci-difftest/actions/runs/48116293712 |
| vw-tofu | job `second`: setup fails (ADR 0073 limit, #499 comment) | job `second`: `tofu-bin` is the wrapper (ADR 0073 limit, #499 comment) | https://github.com/sankalphs/lci-difftest/actions/runs/48116957620 |
| vw-cmake | setupninja build fails (host env: broken pip cmake) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48118096853 |
| vw-min-tofucache | job b (cold), a+b (warm) setup fails (ADR 0073 limit, #499 comment) | `tofu-bin` is the wrapper (ADR 0073 limit, #499 comment) | https://github.com/sankalphs/lci-difftest/actions/runs/48120015437 |
| vw-dart | MATCH (harness exit-code row) | MATCH (harness exit-code row) | https://github.com/sankalphs/lci-difftest/actions/runs/48202282207 |
| vw-beam | n/a (Linux only) | MATCH (harness exit-code row) | https://github.com/sankalphs/lci-difftest/actions/runs/48202578378 |

## Comment candidates
- **#161** lukka/get-cmake (default `useCloudCache: true`) gets no cache service in lci: it logs
  `::warning::Failed to restore: getCacheEntry failed: Cache Service Url not found, unable to restore cache.`, an
  and later `::warning::Failed to save: reserveCache failed: Cache Service Url not found, ...`: two extra warning
  annotations that GitHub does not have (GitHub: `Cloud cache miss.`, then a saved entry). Run
  https://github.com/sankalphs/lci-difftest/actions/runs/48118096853 (job getcmake), both OS.
- **#499** (closed, design question; ADR 0073 Consequences: "A job whose action takes another path after a
  `tc.find` hit (#499) can pass or fail by what earlier jobs, runs or repositories put in the tool cache. It is a
  known limit"). New example, from a single action with default inputs except `cache: true`:
  `opentofu/setup-opentofu@v1` with `cache: true` and the default `tofu_wrapper: true` caches tofu with
  `tc.cacheDir`, then `installWrapper` renames `tofu(.exe)` to `tofu-bin(.exe)` and copies the JS wrapper to `tofu`
  INSIDE the tool-cache entry. The next job or run that finds the entry (`tc.find`) renames again:
  - Windows: `::error::Unable to move <toolcache>\tofu\1.8.8\amd64\tofu.exe to ...\tofu-bin.exe.` /
    `ENOENT ... rename`: the setup step fails (false red) in every later job and run on the machine, for every
    repository, until `<toolcache>\tofu\1.8.8` is deleted.
  - Linux: setup passes, but `tofu-bin` is now the wrapper script (`#!` first bytes). A wrapped `tofu` call would
    then start the wrapper again and again (expected from the code; not run, to protect host memory).
  - This rename is the action's own defect on any kept tool cache (self-hosted runners too); lci differs from GitHub
    only by the cache lifetime (one kept `RUNNER_TOOL_CACHE`, `internal/runner/env.go:257`).
  - GitHub (all green, `*_setup=success`, `*_bin_is_script=0`):
    https://github.com/sankalphs/lci-difftest/actions/runs/48120015437 (fixture `vw-min-tofucache`, jobs `a` and `b`
    with the same setup step); also https://github.com/sankalphs/lci-difftest/actions/runs/48116957620 (`vw-tofu`).
  - lci 5b2d0a9 (`.lci.yml` `remote_actions: true`, private `LCI_TOOL_CACHE`, `--parallel 1`): cold cache, job `b`
    fails (Windows) / `b_bin_is_script=1` (Linux); second run on the warm cache, job `a` too.
  - Repro: `export LCI_TOOL_CACHE=$(mktemp -d)`; `lci run --json --no-cache` twice.
- **#45** (any file in RUNNER_TOOL_CACHE persists): the setup-opentofu case above is the same root (a setup action
  changes a kept tool-cache entry); add as an example if #499 stays closed.

## Notes
- All lci runs used `findings/vw_tool.py` (copy of vm_tool.py): private `LCI_TOOL_CACHE` (`%TEMP%\vw-tc`,
  WSL `/tmp/vw-tc`, seeded with the node 24 entry only), `--parallel 1`. Logs: findings/out_vw_1..4.log.
- Not tested: ilammy/msvc-dev-cmd (host has no Visual Studio, BRIEF); setup-beam on Windows (OTP installer);
  ashutoshvarma/setup-ninja (seanmiddleditch/gha-setup-ninja covered the same surface); Dart `stable`/channels
  (one SDK version only, download budget); `terraform_version` forms `latest` and other ranges (only 1.9.8,
  `~1.9.0`, 9.9.9). Mix project test failure: covered by YT.
- Fixture hygiene: Terraform/OpenTofu jobs set `TF_CLI_CONFIG_FILE` and `CHECKPOINT_DISABLE`; Dart job moves
  HOME/APPDATA; setup-beam job sets `MIX_HOME`/`HEX_HOME` and `install-hex/rebar: false`. Checked after the
  runs: `tofu init` (vw-tofu) created an EMPTY `%APPDATA%\terraform.d` (Windows) and `~/.terraform.d` (WSL) in the
  real home (ADR 0087; GitHub does the same in its home). Both removed with `rmdir`. No other writes under ~
  (terraformrc/tofurc/dart/pub/mix/hex paths checked by mtime). Shared tool caches unchanged on both hosts
  (Windows listing diff empty; WSL listing md5 same as before, 98 entries).
- lci runs node20 actions (setup-opentofu, setup-ninja, setup-terraform) on node 20.20.2 (downloads node 20 into
  the tool cache); GitHub forces Node 24. That is #62 (closed).
- Download total about 1.3 GB (terraform 4x, tofu 2x, cmake+ninja 2x, dart 2x ~ 200 MB each, OTP+elixir 1x, node 20).

## Checked and matching
- hashicorp/setup-terraform@v3 (vw-tf, both OS): `terraform_version` 1.9.8 and `~1.9.0`, invalid 9.9.9 (step fails, c-o-e);
  wrapper true: dir holds `terraform` (JS) + `terraform-bin(.exe)`, `TERRAFORM_CLI_PATH`, outputs `stdout`/`stderr`/
  `exitcode` of later steps (validate fail exit 1 + stderr text, `plan -detailed-exitcode` = success/2, apply,
  `output -raw`, `fmt -check` = failure/3/main.tf, last-of-two-calls wins); Windows pwsh `Get-Command terraform` =
  Application, but running it throws (ERR) on both; cmd `terraform version` fails on both; wrapper false: no
  outputs, no `TERRAFORM_CLI_PATH`. ~/.terraformrc / %APPDATA%\terraform.rc not written (no token).
- opentofu/setup-opentofu@v1 (vw-tofu): `tofu_version_file`, missing version file (warning, input used), wrapper
  outputs of later steps (validate failure/1 + stderr text), wrapper false. The action.yml `outputs.*.value` of this
  node action (`'Wrapper was not activated'`, `'126'`) is ignored on both: setup step outputs are empty.
- lukka/get-cmake@v4.5.1 (`cmakeVersion: ~3.31.0`, `ninjaVersion: 1.12.1`): versions 3.31.12 / 1.12.1 come first on
  PATH over the host copies (bash, pwsh, cmd), `cmake-path`/`ninja-path` outputs, Ninja-generator configure of a
  `project(NONE)`, failing custom target, `cmake -P` FATAL_ERROR, Linux C compile error (exit codes and outcomes).
- seanmiddleditch/gha-setup-ninja@v6 (`version: 1.11.1`, `destination` under runner.temp): ninja 1.11.1 first on
  PATH, dir content; Linux build and failing build edge match.
- dart-lang/setup-dart@v1 (vw-dart, `sdk: 3.5.4`, HOME/APPDATA/LOCALAPPDATA/USERPROFILE moved under runner.temp
  with GITHUB_ENV before the action): `dart-version` output, `dart --version`, `DART_HOME`, `PUB_CACHE` under the
  moved home (the GITHUB_ENV HOME reaches the node action), pub bin dir on PATH, `dart bin/ok.dart` in bash and
  pwsh, `exit(3)`, `dart analyze` error, run of a type error; invalid `sdk: 0.0.1-nope` fails with empty output.
- erlef/setup-beam@v1 (vw-beam, Linux, `version-type: strict`): `26.2.5.21` + elixir `1.16.3` installs (outputs
  `OTP-26.2.5.21`, `v1.16.3-otp-26`, `INSTALL_DIR_FOR_OTP/ELIXIR` set); `26` under strict fails with empty outputs.

## Ruled out
- vw-cmake setupninja (Windows) build step fails: the rule runs `cmake -E copy`, and the Windows host `cmake`
  (pip, `%APPDATA%\Python\Python313\Scripts`) exits 1 with no output (`cmake -E echo hi` fails outside lci too).
  Environment.
- vw-tf `ver_stderr_len`: the stderr is terraform's "Unable to open CLI configuration file <path>" warning; the
  path (`TF_CLI_CONFIG_FILE` under runner.temp) differs per host. Fixture artifact.
- vw-tf badver, vw-dart badsdk, vw-beam strict(26), vw-tofu/second "failing exit codes GitHub=[] lci=[1]": a failed
  node action step under continue-on-error (GitHub logs print no exit code for it; harness artifact, see yt.md).
