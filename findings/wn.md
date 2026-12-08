# WN: file-command parsing (GITHUB_OUTPUT, GITHUB_ENV, GITHUB_STATE, GITHUB_PATH)

lci 5b2d0a9 (Windows host + WSL Ubuntu-26.04) against GitHub Actions. Status: done.

Prior coverage (not repeated): XJ (GITHUB_OUTPUT grammar, commands), XH (GITHUB_ENV grammar, names, values,
GITHUB_PATH order), WD (`::set-env`/`::add-path`, runner names), YG/YS (well-formed GITHUB_STATE, pre/post).
Gaps aimed at: malformed GITHUB_STATE, bad files written in pre/post/composite phases, Windows writers
(cmd, powershell 5.1, pwsh), GITHUB_PATH odd bytes, planted CR/heredoc bugs.

## 1. (low) GITHUB_STATE line with an empty name (`=x`, `=`) fails the step in lci; GitHub accepts it as state `""` (`STATE_` in the post) and applies the later lines

- OS: both (Windows host and WSL). lci 0.0.0-dev+5b2d0a9. Severity: low. It is a false red, and a `pre:` or
  `post:` that writes such a line fails the whole job in lci (in `pre:` every main step is then skipped). But
  `@actions/core` `saveState('', v)` writes the heredoc form `<<ghadelimiter_...`, which fails on both (case
  `emptynamehd` matches), so only a hand-written `=value` line reaches this.
- Minimal workflow (`fixtures/wn-min-stateempty`, branch fx/wn-min-stateempty):

```yaml
# .github/actions/st/action.yml: runs: {using: node24, main: main.js, post: post.js}
# main.js: require('fs').appendFileSync(process.env.GITHUB_STATE, 'before=1\n=x\nafter=2\n');
# post.js: prints DIFF::post_state=<every STATE_* name:value, sorted>
jobs:
  state:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - id: run
        shell: bash
        run: printf 'before=1\n=x\nafter=2\n' >> "$GITHUB_STATE"
      - id: act
        uses: ./.github/actions/st
      - if: always()
        shell: bash
        run: echo "DIFF::outcomes=${{ steps.run.outcome }}-${{ steps.act.outcome }}"
```

- Reproduce: `git clone -b fx/wn-min-stateempty https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
  lci run --json --os-policy strict --no-cache` (or `python harness/difftest.py all wn-min-stateempty`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48000642584 (wn-min-stateempty), and
  https://github.com/sankalphs/lci-difftest/actions/runs/48000204005 for `wn-state`, both OSes):
  `outcomes=success-success`, job `success`; post `post_state="STATE_":"x"|"STATE_after":"2"|"STATE_before":"1"`.
  Same for a bare `=` line (`"STATE_":""`). Seen in the runs: GitHub keeps the empty name for GITHUB_STATE only;
  GITHUB_OUTPUT `=x` and GITHUB_ENV `=x` fail the step on GitHub too (`srun`, they match). Runner source not read.
- Actual (lci, Windows and WSL): the `run:` step fails (`GITHUB_STATE: line 2: no name before '='`), so
  `outcomes=failure-skipped`, job `failure`, no post. With `continue-on-error` on the action step (`wn-state`
  `smain`), its post sees only `"STATE_before":"1"`: the parse stops at `=x` and `after` is lost.
- The minimal fixture confirms the `run:` half (the action step is skipped in lci). `wn-fc3` (`twice`, `casemix`,
  below) is the small confirmation of the node-action main + post half.
- Seen in every phase in `wn-state` (run 48000204005):
  - main of a repository node action (`smain` `o_emptyname`, `o_eqonly`), a `run:` step (`srun` `o_r_emptyname`,
    `o_r_eqonly`), a composite inner run step and a node action inside a composite (`scomp`).
  - `post:` (`p_post_state_emptyname`): GitHub job `success`, lci job `failure`.
  - `pre:` (`p_pre_state_emptyname`): GitHub pre passes, the main step sees `STATE_`, `STATE_before`, `STATE_after`,
    job `success`; lci fails the pre, skips both main steps (`w_outcome=skipped`), job `failure`.
- More forms (`wn-fc3`, run https://github.com/sankalphs/lci-difftest/actions/runs/48000867078, both OSes): `=a` then
  `=b` gives `STATE_=b` (last wins) and `k=1` after it applies; `=x` then `StAtE=y` gives `STATE_` and `STATE_StAtE`
  (step `success` on GitHub, `failure` in lci). `=<<EOF` is a plain line on GitHub (`STATE_=<<EOF`); the next line `v`
  then fails the step on both, but GitHub's post still sees `STATE_=<<EOF`, lci's sees nothing.
- Likely cause: `internal/runner/envfile.go:37-38` (5b2d0a9; same on main) `parseEnvFile` refuses `eq == 0` for all
  three files. `readFileCommands` (`internal/runner/step.go:553-576`) should take the empty name for GITHUB_STATE and
  refuse it only for GITHUB_ENV/GITHUB_OUTPUT (where GitHub also stops at that line). ADR 0033 says only "a bad file
  fails the step".
- Not a reversed fix: the check is from the first commit of the parser (`git log -S "no name before"`:
  297314b0 feat(runner): env files, workflow commands, masking and outputs (3.4)).
- Duplicate check: `gh issue list -R sankalphs/lci --search "GITHUB_STATE"` / `"GITHUB_STATE empty name"` and
  `-R Sathvikar01/lci --search GITHUB_STATE` / `"empty name"`: no match (#122 is decoding; Sathvikar01/lci#237 is an
  old Windows value; Sathvikar01/lci#866 and Sathvikar01/lci#864 are load-time empty names).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wn-state | finding 1 (smain, srun, scomp, p_post_state_emptyname, p_pre_state_emptyname); #386 (scomp inner post); #123 (snul); step-list noise (pre/post order, #202 default step names) | same | 48000204005 |
| wn-wr | #123 comment (spathnul) | #122 comment (spath invalid UTF-8), #123 comment (spathnul) | 48000213468 |
| wn-app (planted bugs) | MATCH | MATCH | 48000220518 |
| wn-min-stateempty | finding 1 | finding 1 | 48000642584 |
| wn-fc2 (my `\n` regex was mangled: each case is one line) | finding 1 (4 cases) | same | 48000649497 |
| wn-fc3 | finding 1 (twice, cmdmix, hdempty, casemix posts; outcomes a, e) | same | 48000867078 |

## Comment candidates

- **#123** (NUL in output/GITHUB_ENV value): the same root also hits GITHUB_PATH and GITHUB_STATE. A GITHUB_PATH line `wnp_n<NUL>z` (`wn-wr` `spathnul`, run https://github.com/sankalphs/lci-difftest/actions/runs/48000213468, both OSes): GitHub cuts the entry at the NUL (`pn_path=["wnp_n"]`) and later steps run; in lci every later step fails (`shell bash ... could not start: exec: environment variable contains NUL`, code `env.shell_start_failed`, reproduced on Windows). A GITHUB_STATE `a=x<NUL>y` (`wn-state` `snul`, run https://github.com/sankalphs/lci-difftest/actions/runs/48000204005): GitHub's post sees `STATE_a=x`; the lci post prints nothing (same root; error text not read). 5b2d0a9 has no `cutNUL`; main's `internal/executor/local.go` `cutNUL` should cover both.
- **#122** (decoding; its body does not name GITHUB_PATH): Linux `wn-wr` `spath` (run 48000213468): a GITHUB_PATH line `wnp_bad` + byte 0xFF gives `wnp_bad` + U+FFFD on GitHub and the raw byte in lci (python sees the surrogate escape U+DCFF). 5b2d0a9 `parsePathFile` uses the same `decodeText`; main's `validUTF8` should fix it. Windows matched.
- **#386** (nested repository action post skipped with its main): seen again in `wn-state` `scomp`. When the composite's first inner step fails, GitHub still runs the inner `st` action's post (`cin_c_state_noeq_post_ran=yes`, `cin_c_env_noeq_post_*`); lci runs no post. No new information.

## Notes

- Planted bugs (`wn-app`): `version.txt` is `1.2.3` + CRLF (`-text`); `echo "version=$(cat version.txt)"` keeps the
  CR. On Linux the output is `1.2.3` + CR (`ver_len=6`, `chk` fails, the deploy `if:` and `pub_linux` skip); on
  Windows the CRLF line end is removed by the parser (`ver_len=5`, `pub_win` runs). The heredoc with `EOF ` as the
  end line fails `cfg` ("Matching delimiter not found") and `DEPLOY_TARGET` stays unset, so the deploy step exits 3.
  lci matched all of this on both OSes.
- `wn-state` uses a repository action (`sankalphs/lci-difftest/.github/actions/st@fx/wn-state`, `.lci.yml`
  `remote_actions: true`) so that `pre:` runs on GitHub. Keep branch fx/wn-state for repro.
- `findings/wn_gen_state.py <fixture dir>` regenerates `wn-state.yml`.
- WSL ran normally for all runs.

## Checked and matching

GitHub values from both legs; lci gave the same on both OSes unless noted.

- GITHUB_STATE from a node action main (`wn-state` `smain`): well-formed `a`/heredoc, `noeq` (no `=`), unclosed
  heredoc, empty delimiter (`h<<`), heredoc with empty name (`<<EOF`), CRLF lines (Linux keeps CR, Windows strips),
  UTF-8 BOM, no final newline, heredoc end without newline, 100 000-char value, ` sp = v ` (name ` sp `), lone CR
  (`a=1` CR `b=2` is one entry), `a=b<<EOF` (plain entry) then `h<<c=d`. Failing cases: step `failure`, earlier
  entries reach the post, later ones do not.
- GITHUB_STATE in `run:` steps: no `=` and unclosed heredoc fail on both. GITHUB_ENV `=x` and GITHUB_OUTPUT `=x`
  in `run:` steps fail on both; entries before apply (`r_out_before=1`, `r_env=1_unset`).
- Phases: GITHUB_ENV `noeq` and `=x` written in `pre:` fail the pre on both and skip the main steps; GITHUB_STATE
  `noeq` in `pre:` the same; GITHUB_ENV `noeq`/`=x`/well-formed written in `post:` (job result and what a later post
  sees); GITHUB_STATE `noeq` in `post:`; GITHUB_OUTPUT from `pre:` (not visible in `steps.w.outputs`); composite
  inner GITHUB_STATE/GITHUB_ENV `noeq` (composite fails on both).
- Windows writers (`wn-wr` `winwr`): cmd `echo N=v>>file`, `echo N=v >> file` (value with trailing blank),
  `(echo N^<^<EOF& echo l1& echo EOF)>>file`; Windows PowerShell 5.1 `>>` (UTF-16), `Add-Content` (heredoc lines),
  `Set-Content -Encoding UTF8` then `Out-File -Encoding ascii -Append`, `Out-File -Encoding utf8`; pwsh `>>` and
  `Add-Content` heredoc. Names, values, outputs and outcomes match.
- pwsh writers on both OSes (`pwshwr`), including `Out-File -Encoding utf8BOM -Append` after other lines.
- GITHUB_PATH (`spath`): UTF-8 BOM line, UTF-16LE file with BOM, BOM in the middle (kept as U+FEFF in the entry on
  both), order of entries. Windows: invalid UTF-8 entry matches.
- Env case (`wn-fc2`/`wn-fc3` `envcase`): job `env: Foo` + GITHUB_ENV `FOO`: `${{ env.FOO }}`, `env.Foo`,
  `env.foo`, `env.wnbar` (written as `WNBAR`) and `toJSON(env)` key presence, and the process env on Linux (two
  variables) and Windows (one): all match.
- `::save-state name=::c` fails the step on both. A name of one blank or a tab (` =a`, tab `=b`) is kept on both.

## Ruled out

- `wn-state` "steps differ" in the pre/post jobs: lci lists `Pre`/`Post` steps after the main steps and keeps raw
  `${{ }}` in default step names (#202); the outcomes and markers match except finding 1.
- `wn-app` Linux took 0.3 s: lci ran only the ubuntu-latest legs (`--os-policy strict`); markers present and equal.
