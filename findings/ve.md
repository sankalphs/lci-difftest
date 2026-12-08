# Findings ve (Ruby: ruby/setup-ruby@v1 input forms, bundler, BUNDLE_* env, tool-cache state)

lci 0.0.0-dev+5b2d0a9 (Windows and WSL Ubuntu-26.04). setup-ruby v1 = 7eaac3fe3108dfb746bef3a3c1a21344d57923c7 on both
sides. WF (wf.md) already covered the main setup-ruby flow (versions, `.ruby-version`, `bundler-cache`,
`working-directory`, no lockfile, `bundler: none`, unknown version, PATH cleanup, minitest/rspec failures). VE covers
the forms WF did not run.

No new lci bug. Every difference maps to a known issue (#45, #161, #62/#99) or to the exit-code artifact of node
action steps in the harness.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ve-rb1 (`--isolate --parallel 1`) | MATCH (ubuntu-only, skipped) | leak-b 2 markers (#45 comment candidate); 3 node-action exit-code artifacts | https://github.com/sankalphs/lci-difftest/actions/runs/48075708396 |
| ve-rb2 (`--isolate --parallel 1`, lci tool cache seeded) | MATCH (ubuntu-only, skipped) | MATCH (2 node-action exit-code artifacts) | https://github.com/sankalphs/lci-difftest/actions/runs/48076462115 |

## Comment candidates

- **#45** (writes into a shared tool cache persist): setup-ruby makes a concrete case. Without `GEM_HOME`, setup-ruby's
  own `gem install bundler -v <x>` and a step's `gem install` write into the Ruby prefix in the tool cache. A later
  job of the same run sees them. ve-rb1 `leak-a` (`bundler: '2.5.22'`, `gem install rake -v 13.0.6`), then `leak-b`
  (`needs: leak-a`, `bundler: none`): GitHub `gem list bundler` = `bundler (default: 2.6.9)`, `rake (13.2.1)`; lci
  `bundler (default: 2.6.9, 2.5.22)`, `rake (13.2.1, 13.0.6)` (run 48075708396). The two gems were still installed
  in the prefix after the run ended (VE uninstalled them by hand), so later runs and other repositories see them too.
  On Linux the default prefix is setup-ruby's fixed `/opt/hostedtoolcache`, not lci's `RUNNER_TOOL_CACHE`. With
  `self-hosted: true` the prefix is under `RUNNER_TOOL_CACHE`; persistence there was not tested (ve-rb2 used a symlinked
  entry and set `GEM_HOME`). Low; the WC comment on #45 already says "any file in RUNNER_TOOL_CACHE persists".
- **#209** (steps write global files in the real home): `ruby/setup-ruby@v1` writes `~/.gemrc` (`gem: --no-document`)
  when it is missing (`createGemRC`, `os.homedir()`), and bundler writes `~/.bundle`. ve-rb1 marker `tv.gemrc=gem:
  --no-document` under a redirected HOME on both sides. Under lci with the real HOME (ADR 0087) the file stays: the
  WSL `~/.gemrc` dated 2026-12-07 13:40 UTC came from an earlier lci run of setup-ruby (YL or WF). Low.
- **#161** already lists setup-ruby `bundler-cache`; ve-rb1/ve-rb2 show the same two `Failed to restore`/`Failed to
  save: ... Cache Service Url not found` warnings. Nothing to add.

## Notes

- WSL: `/opt/hostedtoolcache` was created as root (owner sankalp) at 2026-12-08 13:56 UTC, as WF did. setup-ruby
  installed Ruby 3.4.13 there (85 MB). Removed at the end.
- ve-rb2 seeded the WSL lci tool cache: `~/.cache/lci/toolcache/Ruby/3.4.13/x64` (symlink to the
  `/opt/hostedtoolcache` prefix) plus `x64.complete`. Removed at the end. GitHub's ubuntu-26.04 image has Ruby 3.4.13
  in its tool cache, so `self-hosted: true` + `ruby-version: '3.4'` passes there without a download.
- Every job set `HOME=$RUNNER_TEMP/h` through `GITHUB_ENV` before setup-ruby, because setup-ruby writes `~/.gemrc`
  (`createGemRC`, `os.homedir()`) and bundler writes `~/.bundle`. A `find ~ -newer <stamp>` after each run showed no
  writes in the WSL home except the harness work dir (and `~/.cache/powershell/StartupProfileData-NonInteractive`,
  not from VE: no VE step runs pwsh).
- WSL `~/.gemrc` (`gem: --no-document`, 2026-12-07 13:40 UTC) existed before VE. Left in place (see #209 above).
- Fixture defects in ve-rb1 (same on both sides, no effect on the compare): the `frozen` control step `ok` fails on
  both with `uninitialized constant Rainbow::VERSION` after a good `bundle install` (my script); `ge.rake_rc` and
  `ge.summary` print nothing because `bash -e` stops the report step at the failing `rake test` (step fails rc 1 on
  both). The planted rake failure is compared in ve-rb2 instead.
- GitHub `rubygems:` input, `ruby-version: head`, rubocop: not tested (they only exercise the action's own JS; no lci
  surface beyond what ve-rb1 covers).
- Two matrix legs that install the same Ruby into one prefix at once (lci runs legs on one host; setup-ruby says "do
  not install in parallel") were not tested (`--parallel 1` rule).
- Harness: lci exit codes `[1]` for failed node-action steps vs GitHub `[]` are the known node-action exit-code
  artifact (wf.md).

## Checked and matching

ve-rb1 (Linux): `.tool-versions` (`nodejs ...` line before `ruby 3.4`) via `working-directory: tv`; `mise.toml`
(`ruby = "3.4" # pinned`) via `working-directory: ./mise/`; default `ruby-version` with no version file (fails, same
error); `working-directory` that does not exist (fails, ENOENT chdir); `bundler: latest` (installs 4.1.1, `bundle -v`
follows `BUNDLED WITH 2.6.9`); `bundler: '2.5.22'`; `bundler: abc` (fails `Cannot parse bundler input`, no
`ruby-prefix` output); `BUNDLE_GEMFILE=sub/Gemfile.app` + `bundler-cache` + `cache-version: v7` (`sub/.bundle/config`
`BUNDLE_PATH`/`BUNDLE_DEPLOYMENT`, `vendor/bundle` gems, `cache-hit` empty on both); `BUNDLE_GEMFILE` to a missing file
(fails, same error); `BUNDLE_FROZEN=true bundle install` with a Gemfile/lock mismatch (`because frozen mode is set`,
rc 16 on both); `deployment true` install (rc 16 on both); the unfrozen install changes `Gemfile.lock` on both; outputs and outcomes of every continue-on-error step; `~/.gemrc` content under the redirected HOME;
PATH/`gem`/`bundle` locations under the prefix; `GEM_HOME`; annotations (same texts; only paths in stack traces,
the Node 20 deprecation warning #62/#99 and the #161 cache warnings differ).
All 46 ve-rb1 marker keys are present on both sides (no key only on one side).
ve-rb2 (Linux): `self-hosted: true` finds Ruby in `RUNNER_TOOL_CACHE` (prefix under it, `Ruby/3.4.13/x64`, ruby first
on PATH), `bundler-cache` under it, `bundle exec rake test` planted failure (rc 1, `2 runs, 2 assertions, 1 failures`);
`self-hosted: 'true'` with a missing version (`core.error` + `process.exit(1)`: step fails, `if: failure()` step runs
or skips the same, without continue-on-error the next step is skipped and `job.status` is `failure`). The error
annotation text matches except the tool cache path.

## Ruled out

- **Windows host**: setup-ruby throws `Could not find Windows version` at `getOSNameVersion()` (host is
  `Windows 11 Home Single Language`; the action accepts only Standard/Datacenter/Enterprise), before it writes
  anything, also with `self-hosted: true`. The host has no `ruby`. No Windows leg was run (yl.md, wf.md).
- **WSL default flow** needs `/opt/hostedtoolcache` (setup-ruby ignores `RUNNER_TOOL_CACHE` on a supported image;
  prebuilt rubies embed that prefix): environment, as in yl.md. VE created the directory as root for the runs.
- **Shared tool cache across jobs/runs** (leak-a/leak-b): design (ADR 0073) and #45; see Comment candidates.
- **setup-ruby `bundler-cache` never restores under lci**: #161.
