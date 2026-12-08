# Findings wh: secrets and masking (what later steps and jobs see)

lci `0.0.0-dev+5b2d0a9` on Windows and in WSL Ubuntu-26.04. GitHub secrets are dummy repo-level `WH_*` values
(deleted after the runs). lci gets the same values from `secret_file: wh.env` in each fixture's `.lci.yml`, and
`WH_ENVSEC` / `WH_TOK` through `--secret NAME` from the environment of lci (`difftest.json` `lci_args`; WSL gets
the variable through `WSLENV`). The first step of `wh-sec` prints the length and a hash of every secret (`len_*`
markers): they match on GitHub, Windows lci and WSL lci, so both sides had the same bytes.

The lci source at `D:\Coding\lci` HEAD (`a3405dea`) is newer than the build. It already fixes #32, #174, #240 and
#175 (`git log 5b2d0a9..HEAD -- internal/runner/output.go`). Cause lines below are from `git show 5b2d0a9:<file>`
unless they say HEAD.

## 1. A secret given with `--secret NAME` is in the environment of every step; GitHub gives it to no step unless `env:` maps it

- OS: both. Severity: low-medium (a false ADR claim on the documented secret path; partly host-env design).
- ADR 0034 says: "Secrets do not go into the step environment by themselves. A step gets a secret only through `env:`
  or an expression, as on GitHub." For `--secret NAME`, lci reads the value from its own environment, and ADR 0032
  says "Process environment, lowest first: the host environment, `CI=true`, the `env` context, the runner
  variables". So `NAME` is set in every step, also in steps and actions that never read `secrets.NAME`. lci does
  not remove the `--secret` names from the step environment. The ADR 0034 sentence is false for `--secret`, the
  documented way to give a token.
- Control (no `--secret`, same `WH_TOK` in the environment of lci, Windows, local clone): `tok_in_env=set`,
  `tok_len=17`, `pwsh_tok_set=True`, `mapped_len=0`. So any host variable passes (ADR 0032 design). With
  `--secret` the name also passes; only its masking changes. The bug is narrow: `--secret` turns a host variable
  into a secret but leaves it in the step environment, against ADR 0034.
- Impact:
  - False green: a step that needs the token but does not map it works in lci and fails on GitHub. The documented
    examples are exactly the names that tools read by themselves: `--secret NPM_TOKEN` (`.npmrc` `${NPM_TOKEN}`) and
    `GITHUB_TOKEN=$(gh auth token) lci run --secret GITHUB_TOKEN` (`gh`, octokit, many actions read `GITHUB_TOKEN`).
    The same false green holds for any host variable (design); the point here is that the user marked these names
    as secrets, and the ADR promises GitHub's behaviour for them.
  - Exposure: every process of the run (third-party actions, test code, install scripts) can read the value. The log
    masks it, but a process can send or write it.
- HEAD (`a3405dea`) has no filter either (`internal/executor/local.go:114-117` is unchanged).
- Minimal workflow: `fixtures/wh-min-envleak` (branch `fx/wh-min-envleak`), `lci_args: --secret WH_TOK`.

```yaml
name: leak
on: push
jobs:
  leak:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        run: |
          echo "DIFF::tok_in_env=$([ -n "${WH_TOK+x}" ] && echo set || echo unset)"
          echo "DIFF::tok_len=${#WH_TOK}"
      - shell: pwsh
        run: Write-Output "DIFF::pwsh_tok_set=$(Test-Path env:WH_TOK)"
      - shell: bash
        env:
          T: ${{ secrets.WH_TOK }}
        run: echo "DIFF::mapped_len=${#T}"
```

- Steps: `gh secret set WH_TOK --body wh-tok-dummy-7342`; in a clone of `fx/wh-min-envleak`:
  `WH_TOK=wh-tok-dummy-7342 lci run --json --no-cache --secret WH_TOK`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47992607041, both OS):
  `tok_in_env=unset`, `tok_len=0`, `pwsh_tok_set=False`, `mapped_len=17`.
- Actual (lci, Windows and WSL, `--secret WH_TOK`): `tok_in_env=set`, `tok_len=17`, `pwsh_tok_set=True`,
  `mapped_len=17`. The log masks the value (`***`), so only the presence and the length show.
- First seen in `wh-sec` (`envleak` step, run https://github.com/sankalphs/lci-difftest/actions/runs/47992006897):
  GitHub `envleak_es=[unset]`, `envleak_es_len=0` on both OS; lci Windows and WSL `envleak_es=[***]`,
  `envleak_es_len=15`. A `secret_file` secret (`WH_A`) is not in the step environment on either side
  (`envleak_a=[unset]`).
- Likely cause (5b2d0a9, same on HEAD): `internal/config/secrets.go:45` (`--secret` reads the value with
  `lookup(name)` from the environment of lci) and `internal/executor/local.go:114` (step base environment = `os.Environ`, no filter). A fix: drop the `--secret`
  names from the step base environment (only those names; other host variables stay, ADR 0032).
- Duplicate check: searched "secret environment step", "--secret env inherit", "secret host environment",
  "secret leaks env" on sankalphs/lci, and "secret environment" on Sathvikar01/lci: none. Related: Sathvikar01/lci#315 (empty
  variable reported as missing by `--secret`, another `--secret` bug), #272 (github.token).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| wh-sec | 6 diffs: `envleak_es*` (finding 1); `b64`, `b64x`, `qbare`, `qsingle` (#32, fixed on HEAD) | 8 diffs: same + `o_B`, `o_U` (#32 job outputs) |
| wh-r-callwith | MATCH (both refuse) | MATCH (both refuse) |
| wh-r-callout | MATCH (both refuse) | MATCH (both refuse) |
| wh-min-envleak | 3 diffs (finding 1) | 3 diffs (finding 1) |
| wh-more | MATCH (caller row only in lci: harness) | MATCH (caller row only in lci: harness) |
| wh-nodedef | MATCH | MATCH |

## Comment candidates

- **#358**: a mask that covers the command part of an annotation line drops the annotation in lci. Secret
  `WH_CMD` = `::notice::wh-cmd-note-3`, step `echo "$CMD"` (`wh-sec`, run 47992006897): GitHub parses the raw
  line and makes a notice `wh-cmd-note-3` (log `##[notice]wh-cmd-note-3`); lci masks the line to `***` first and
  makes no annotation (`output.go:358`, `splitCommand(masked)` fails). From the source (not run): the same should
  happen when a short secret hits the command name (`::error::` with a secret `rr`). Same root cause as #358 (mask before parse); only annotations
  are affected (other commands are parsed from the raw line).
- **#32**: the job-output side. GitHub skips a job output that holds an encoded form of a secret: `b64`
  (base64 of `WH_A`) and `unq` (`WH_QUOTED` = `"wh-quoted-61"` without its quotes, the TrimDoubleQuotes encoder)
  give `Skip output 'b64'/'unq' since it may contain secret.` and an empty `needs.produce.outputs.*`. lci passes
  both (`o_B=20`, `o_U=12`). Fixed on HEAD if the job-output check uses the masker with `encodedForms`
  (885d39f6); worth a test there.

## Notes

- Not run by WH (earlier children covered them): secrets in `env:` names (#105); the `secrets` context in a composite
  action, masks across jobs, `secrets.*` in `if:` and other refused keys (ZP); padded, multi-line and 1-3 character
  secrets, JSON/URL/base64 forms (#174, #32, YJ, ZP); `toJSON(secrets)` (forbidden).
- No `--isolate` run was made, so no lci slot entries exist for `wh-*`.

- `consume` in `wh-sec` is an ubuntu-only job, so Windows lci (`--os-policy strict`) does not run it. The job-output
  checks there are WSL-only; `wh-more` uses matrix consumers.

## Checked and matching

GitHub run https://github.com/sankalphs/lci-difftest/actions/runs/47992006897 (`wh-sec`), lci Windows and WSL:

- Workflow-level `env:` from a secret: masked in steps (`wfenv=[***]`), same length.
- A secret that is a substring of another (`WH_SUB` = `longsec` in `WH_LONG`): `long=[***]`, `long_x=[x***x]`,
  `sub_x=[x***x]` on both. Overlapping secrets (`whovQ7` + `Q7whov2` in `whovQ7whov2`): `ov=[***]` on both;
  `ov_rev=[Q7***]` on both.
- A secret with literal double quotes: `qfull=[***]` on both (the bare form is #32).
- Upper-case form and reversed form of a secret: not masked on both.
- Job outputs (`wh-sec` `consume` is ubuntu-only: WSL lci only): `${{ secrets.X }}` direct and `pre-${{ secrets.X }}-post` are skipped on both (length 0); a secret
  substring in `x${SUB}x` is skipped on both; a part of a secret (`whov`) passes on both; a missing secret gives
  `''` and `m--m` on both.
- `::add-mask::` in a node action `post` (`postmask`): masks the rest of that post (`postself=[***]`), the `post` of
  an earlier action that runs after it (`postprint=[***]`), and a job output that holds the value (`pmask`, skipped
  on both: GitHub evaluates job outputs after the post steps, lci too).
- Missing secret in `with:` of a local composite action: an input with a `default:` gets `''`, not the default, on
  both (`m_opt=[]`, `m_req=[]`); omitted inputs get the defaults; a required input without a default and not given
  is `''` with no error on both; `INPUT_OPT` is not set in a composite step on both.
- Missing secret in a required action input: `actions/cache@v4` `key: ''` and `actions/upload-artifact@v4`
  `path: ''` fail the step on both (`cachem=failure`, `upm=failure`). GitHub writes the annotations
  `Input required and not supplied: key/path`; lci writes none (#99).
- A step `name:` with a secret: `named *** step` in the lci state directory; no raw value in `windows.json`,
  `linux.json` (except the #32 `qbare` form) or the Windows `.git/lci` run directory.
- `secrets.X` in `with:` of a reusable-workflow call (`wh-r-callwith`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/47992012520) and in an `on.workflow_call.outputs.*.value`
  (`wh-r-callout`, runs 47992019141 and 47992020644): GitHub fails the run with no jobs; lci refuses with
  `config.workflow_invalid` "Unrecognized named-value: 'secrets'".

- `wh-more` (run https://github.com/sankalphs/lci-difftest/actions/runs/47992612959): a reusable callee job that
  runs `::add-mask::` and outputs that value, and a callee job output that holds a secret (`secrets: inherit`):
  both outputs are empty in the caller's next job on both sides (`w_mask_len=0`, `w_sec_len=0`, `w_plain` passes).
  The documented pattern `env: HAS: ${{ secrets.X != '' }}` with a step `if: env.HAS == 'true'`, a missing secret in
  job `env:` (set, empty, falsy in `if:`): same on both.
- `wh-nodedef` (run https://github.com/sankalphs/lci-difftest/actions/runs/47992831049): a local node24 action input
  with a `default:` given a missing secret, `''` or `${{ '' }}` gets `INPUT_*=''` (no default) on both; omitted
  inputs get the defaults on both.
- lci output scan (local `lci run --events` on the `wh-sec` clone, `windows.json`, `linux.json`, Windows `.git/lci`):
  the step name with a secret is `named *** step` in `step.start`; no raw value anywhere except the #32 `qbare`
  marker. `result.missing_secrets` = `[{name: WH_MISSING, jobs: [sec.yml/produce]}]` (correct).

## Ruled out

- `b64`, `b64x`, `qbare`, `qsingle`, `o_B`, `o_U`: #32 (encoded forms; fixed on HEAD).
- Missing `Skip output '...' since it may contain secret.` warnings and shim `Input required` annotations: #99.
- Node 20 deprecation annotation: #99 / #62.
