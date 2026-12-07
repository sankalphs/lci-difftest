# YT findings: Perl, Erlang/Elixir, OCaml (Haskell if small)

lci: Windows and WSL builds of commit 5b2d0a9.

Status: done (run YT2 resumed YT after an API stop). No lci bug found.

Method:
- Fixtures with planted bugs (failing test, compile error in one matrix leg, wrong exit code) for
  shogo82148/actions-setup-perl (`prove`, cpanm, perl-version-file, `shell: perl {0}`),
  erlef/setup-beam (rebar3 eunit, erlc, escript, `mix test`, `shell: elixir {0}`, version-file),
  OCaml with the system compiler + dune (`shell: ocaml {0}`).
- Remote actions run (`.lci.yml` `remote_actions: true`), `--parallel 1`.
- Logs: findings/out_yt_1.log (yt-perl0), out_yt_2.log (yt-perl, yt-beam; WSL beam leg and compare failed),
  out_yt_3.log (rerun of Windows yt-perl, WSL yt-beam, GitHub log refetch), out_yt_4.log (yt-ocaml),
  out_yt_5.log (yt-lang2).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| yt-perl0 | perl_v (Git bash perl 5.42.2 vs 5.42.3: environment) | MATCH |
| yt-perl | modules legs only (host has no `make` for cpanm: environment) | MATCH |
| yt-beam | n/a (Linux only) | MATCH (vfile exit-code row: harness artifact) |
| yt-ocaml | n/a (Linux only) | MATCH |
| yt-lang2 | MATCH (first run: node OOM in a post step, host memory; rerun MATCH) | MATCH |

GitHub runs: yt-perl0 https://github.com/sankalphs/lci-difftest/actions/runs/47857394985,
yt-perl https://github.com/sankalphs/lci-difftest/actions/runs/47857971536,
yt-beam https://github.com/sankalphs/lci-difftest/actions/runs/47857984364,
yt-ocaml https://github.com/sankalphs/lci-difftest/actions/runs/47877696510,
yt-lang2 https://github.com/sankalphs/lci-difftest/actions/runs/47878458716.

Result: 5 fixtures, no lci bug found. All diffs are environment, host memory, or harness artifacts.

## Comment candidates

- **#161** (remote JS actions get no toolkit cache service): shogo82148/actions-setup-perl restores its Perl
  install and module cache with @actions/cache. Under lci every setup-perl job (also jobs without
  `install-modules`) gets a warning annotation "Failed to restore: getCacheEntry failed: Cache Service Url not
  found, unable to restore cache." GitHub has none (`python findings/o_annot_cmp.py yt-perl`, run 47857971536).
  The step still passes and `cache-hit` matches (false / ''), so this is noise, not a wrong result.
- **#96** (problem matchers ignored): setup-perl registers `problem-matcher.json`. On GitHub the planted
  `perl -c lib5/New.pm` error on 5.38 gives 2 error annotations on lib5/New.pm line 3 ("Perl v5.40.0
  required--this is only v5.38.5", "BEGIN failed--compilation aborted"); lci gives none. Another example of a
  third-party action matcher.

## Notes

- First Windows run of yt-perl (out_yt_2.log): lci exited 2 after 0.4 s with a Go runtime fatal dump
  (goroutines `[runnable]` in internal/git.Concurrently, git.go:72, nested from the start-of-run git queries)
  instead of JSON. The harness kept only the last 810 characters, so the `fatal error:` line is lost. Not
  reproduced: the rerun passed, 40 `lci plan --json` and 30 `lci run --json --os-policy strict --no-cache
  --parallel 1` runs on a scratch repo all exited 0. Likely low commit memory on the host (other children);
  if it shows again, keep stderr and read the first line (out of memory / thread creation = environment;
  `concurrent map writes` = a race in the ADR 0123 concurrent git queries).
- The WSL yt-beam leg failed twice inside the harness (`wsl ... local.py` exit 1, no output). The same
  local.py command run from a script file passed (519 s); its linux.json was used for the compare.
- shogo82148/actions-setup-perl hard-codes its tool cache (`C:\hostedtoolcache\windows`,
  `/opt/hostedtoolcache`; src/tool-cache-port.ts `_getCacheDirectory`), not RUNNER_TOOL_CACHE. Under lci it
  writes Perl outside the lci tool cache on both hosts (171 MB and 182 MB here). Action design, not lci.
- Haskell (haskell-actions/setup) skipped: GHC needs ~1.3 GB installed on Linux and ghcup+MSYS2 on Windows;
  over the 2 GB download budget. setup-ocaml skipped: it runs `sudo apt-get` (#208 on WSL) and opam/Cygwin on
  Windows; the system OCaml (apt `ocaml ocaml-dune`, installed in WSL as root for this run) was used.
- WSL `/opt/hostedtoolcache` (owned by the user, so writable) existed from 2026-12-07 15:42 UTC until the YT
  cleanup. lci `--hosted` legs use that path as RUNNER_TOOL_CACHE when it is writable
  (internal/executor/hosted.go), so `--hosted` WSL runs of other children in that window may have used it.
- Cleanup: removed C:\hostedtoolcache, WSL /opt/hostedtoolcache, WSL tool cache `rebar3/3.24.0` and
  `otp/ubuntu-24.04/OTP-26.2.5.21`, `~/.cpanm` (both hosts), WSL `~/.cache/dune`, the fx_yt-* harness clones
  (both hosts), %TEMP%\yt-crash. Left: apt `ocaml` + `ocaml-dune` in WSL (10 packages, see
  /var/log/apt/history.log), because a local rerun of fx/yt-ocaml without them runs `sudo apt-get` and hangs
  (#208); action copies `shogo82148/actions-setup-perl` in both lci action caches.
- erlef/setup-beam on Windows not run (OTP NSIS installer may ask for UAC elevation; see zi.md).

## Checked and matching

- setup-perl: outputs perl-version, perl-hash, cache-hit; perl-version-file; `install-modules` with cpanm
  (Linux), `working-directory`, PERL5LIB with `local`; matrix 5.38/5.40 with a compile error only on 5.38
  (`perl -c`, `use v5.40` features); `prove` failure detection; `shell: perl {0}` exit 3/256, `die`, `$!` die,
  `warn` on stderr, `perl -w {0} --` argument count; planted failing job.
- setup-perl module cache keys (computed by the action, logged as "cache not found for input keys"): lci =
  GitHub on Windows (`setup-perl-module-cache-v1-19a420f5...-cpanm-c89ddcb0...-289a13a6...`) and on Linux
  (`...-v1-f3ee85ac...-cpanm-c89ddcb0...-289a13a6...`).
- setup-beam (Linux): otp/rebar3/elixir outputs, version-file .tool-versions strict, version-file + otp-version
  conflict fails; rebar3 compile/eunit failure; erlc error only on OTP 26 (`maybe`); `erl halt(3)`;
  `shell: escript {0}` (fails on both: escript skips the first line); `mix compile --warnings-as-errors`,
  `mix test` exit 2, `--only`; `shell: elixir {0}` with System.halt(5) and raise; MIX_ENV unset.
- OCaml (Linux, system compiler): dune build/test failure, planted type error, `shell: ocaml {0}` with exit 3,
  uncaught exception, type error; `_build` kept.
- yt-lang2: `shell: perl {0}` writes GITHUB_OUTPUT/GITHUB_ENV (one-line and heredoc) in text mode (CRLF on
  Windows) and in `:raw` mode with explicit CRLF, plus GITHUB_STEP_SUMMARY: every value byte-equal (hex) on
  both OSes. Perl lookup after setup-perl from pwsh, `perl {0}` and (Windows) cmd: the setup version on all;
  PERL5LIB set. setup-perl `post-if: success()`: post skipped after a failed step, run otherwise (both OSes).

## Ruled out

- yt-perl0 Windows `perl_v`: a bash step runs Git for Windows' own /usr/bin/perl (host Git 2.55 has 5.42.2,
  checked with `"C:\Program Files\Git\usr\bin\perl.exe" -e 'print $^V'`; the GitHub image has 5.42.3).
  Environment.
- yt-perl Windows `modules` legs: cpanm cannot configure Try::Tiny ("You probably need to have 'make'"). The
  GitHub Windows log shows "Configuring Try-Tiny-0.32 ... OK"; this host has no `make`/`gmake` on PATH.
  Environment. The module cache restore warning
  ("Cache Service Url not found") is #161.
- yt-beam vfile "failing exit codes GitHub=[] lci=[1]": a failed node action step; GitHub logs print no
  "Process completed with exit code" for it, lci reports the node exit code. Harness artifact; outcomes match.
- yt-lang2 first Windows run: `lookup (windows-latest)` failed in the setup-perl post step with exit
  2147483651 (0x80000003); node printed "Fatal process out of memory: Re-embedded builtins" at isolate start.
  The harness hit "[WinError 1455] The paging file is too small" at the same time. Host memory; the rerun
  matched.
- yt-perl first GitHub fetch: logs of 2 ubuntu jobs were missing (no markers), and a later `gh api` call failed
  once. Refetched; then MATCH.
