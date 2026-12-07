# Findings yj: secrets and log masking

lci `0.0.0-dev+5b2d0a9` on Windows and in WSL Ubuntu-26.04. Secrets on GitHub were dummy repo-level `YJ_*` values
(deleted after the runs). lci got the same values from `secret_file: yj.env` in each fixture's `.lci.yml`. All values,
the dotenv writer and the fixtures come from `findings/yj_gen.py` (`write`, `setsecrets`, `delsecrets`, `scan`).
The first step of each job prints the length and a hash of every secret (`len_*` markers). They match on GitHub,
Windows lci and WSL lci, so both sides had the same bytes.

ZP (`findings/zp.md`) already covered this topic. YJ ran only the cases that ZP did not list.

## 1. A secret that holds `"` or `\` leaks in lci error text: `%q` quoting escapes it, so the mask does not match

- OS: both. Seen on both legs of `yj-min-qerr` and on the Linux leg of `yj-sec` (`errs.yml`).
- Severity: high. GitHub writes `***`. lci writes the value readable, with only `\"` and `\\` added, into the step
  log and the `result.json` step `error`. Without `continue-on-error` (local copy of the fixture, windows leg only),
  the `lci run --json` stdout holds it too: `result.failures[].error` and `tail` are
  `artifact name \"yj\\\"esc\\\\q-22\" is not valid: ...` (JSON text). So the agent sees the value.
- Minimal workflow: `fixtures/yj-min-qerr` (branch `fx/yj-min-qerr`). Secret `YJ_ESC` = `yj"esc\q-22`
  (GitHub repo secret; lci `yj.env`: `YJ_ESC="yj\"esc\\q-22"`).

```yaml
on: push
jobs:
  qerr:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - name: timeout from a secret
        timeout-minutes: ${{ secrets.YJ_ESC }}
        continue-on-error: true
        run: echo "DIFF::ran=1"
      - name: artifact name from a secret
        continue-on-error: true
        uses: actions/upload-artifact@v4
        with:
          name: ${{ secrets.YJ_ESC }}
          path: README.md
      - name: download name from a secret
        continue-on-error: true
        uses: actions/download-artifact@v4
        with:
          name: ${{ secrets.YJ_ESC }}
      - run: echo "DIFF::after=1"
```

- Steps: `python harness/difftest.py all yj-min-qerr`, or in a clone of `fx/yj-min-qerr`: `lci run --json --no-cache`,
  then read `.git/lci/runs/<run>/result.json` (`jobs[].legs[].steps[].error`) and the step logs.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47829274611, both legs):
  - `##[error]The template is not valid. .github/workflows/qerr.yml (Line: 13, Col: 26): Unexpected value '***'`
  - `##[error]The artifact name is not valid: ***. Contains the following character:  Double quote "`
  - `##[error]Unable to download artifact(s): Artifact not found for name: ***`
- Actual (lci, Windows and WSL; same text):
  - `result.json` error: `timeout-minutes: the expression gives the string "yj\"esc\\q-22", not a number`
  - log + error: `##[error]artifact name "yj\"esc\\q-22" is not valid: it must not contain " : < > | * ? \ / or a line break`
  - log + error: `##[error]artifact "yj\"esc\\q-22" was not found in this run; an earlier step or a job in needs: must upload it`
  - `yj-sec` (Linux leg, run https://github.com/sankalphs/lci-difftest/actions/runs/47827483158) also shows
    `##[error]run: expression "hashFiles(secrets.YJ_HPAT)": hashFiles: bad pattern "yj\"[!]\\pat"` (GitHub: the step
    passes with an empty hash, which is #276; the leak is new).
- Likely cause: the error text quotes the value with Go `%q`, and only then `lr.masker.mask(err.Error())` runs
  (`step.go:117`, `step.go:131`, `shim.go:143`). The masker looks for the raw value, but `%q` changes `"` to `\"` and
  `\` to `\\`. Sites run: `internal/runner/control.go:105` (timeout-minutes), `internal/shims/artifact_shims.go:160`
  (upload name), `artifact_shims.go:261` (download name), `internal/expr/hashfiles.go:131`. Same pattern, not run:
  the other `%q` input errors in `artifact_shims.go` and `shims/setup.go` (`retention-days`, `compression-level`,
  `pip-version`, `cache`, ...). `control.go:164` (continue-on-error) quotes only non-string values, so a secret
  probably cannot reach it.
- Note: the escaped text is the JSON-escaped form of the value. GitHub masks that form too (#32), so GitHub would
  mask it even if it wrote it. A fix for #32 that registers the JSON-escaped form would cover `"` and `\`. Go `%q`
  and JSON escapes are different for other bytes, for example `\x01` and `\a`. A direct fix is to mask the value before
  quoting it, or not to quote values in error text.
- Duplicate check: searched "mask quoted", "secret error message", "masked escaped", "secret leak", "mask error",
  "%q mask" on sankalphs/lci and Sathvikar01/lci. Related: #32 (encoded forms of a value are not masked). No issue
  covers lci's own error text. Suggest a new issue that references #32, or a comment on #32 if the orchestrator
  prefers one issue.

## 2. (Windows) A non-ASCII secret printed by pwsh or cmd is not masked: the step writes it in the OEM code page (437)

- OS: windows. Root cause: #144 (lci steps inherit the host console code page; GitHub steps run with 65001).
  This adds a security impact that #144 does not name.
- Severity: high. GitHub writes `***`. lci writes the secret with only its non-ASCII letters changed, so most of it
  can be read (`yj-p\x84ssw\x94rd-\xa47` for `yj-pässwörd-ñ7`; the log shows `yj-p�ssw�rd-�7`). A CJK value becomes
  `yj-??-??`: its ASCII part shows.
- Minimal workflow: `fixtures/yj-min-cp437` (branch `fx/yj-min-cp437`). Secret `YJ_LAT` = `yj-pässwörd-ñ7`.

```yaml
on: push
jobs:
  cp:
    runs-on: windows-latest
    env:
      LAT: ${{ secrets.YJ_LAT }}
    steps:
      - shell: pwsh
        run: |
          Write-Output "DIFF::pw_lat=[$env:LAT]"
          [Console]::Error.WriteLine("DIFF::pwe_lat=[$env:LAT]")
      - shell: cmd
        run: |
          for /f "tokens=2 delims=:" %%a in ('chcp') do echo DIFF::cp=%%a
          echo DIFF::cmd_lat=[%LAT%]
```

- Steps: `python harness/difftest.py all yj-min-cp437` (the harness lci ran with code page 437), or in a clone of
  `fx/yj-min-cp437` from a console where `chcp` prints 437: `lci run --json --no-cache`, then read the step logs.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47830086096): `cp= 65001`,
  `pw_lat=[***]`, `pwe_lat=[***]`, `cmd_lat=[***]`.
- Actual (Windows lci, harness run and a manual run from `cmd /c "chcp 437 && lci run ..."`): `cp= 437`, and
  `pw_lat`, `pwe_lat`, `cmd_lat` = bytes `[yj-p\x84ssw\x94rd-\xa47]` (cp437). In `yj-sec` from a 437 console, `pw_cjk` and
  `cmd_cjk` = `[yj-??-??]`. Git bash `echo` is masked (`bash_lat=[***]`): it writes UTF-8.
- Note: the first `yj-sec` harness run gave `***` for these same steps (they matched GitHub). So the result depends on
  the console that starts lci. An agent that runs lci from a normal en-US console gets the leak.
- Likely cause: the step gets the host code page (#144). `stepOutput` (`internal/runner/output.go`) masks the raw bytes.
  The UTF-8 secret does not match the cp437 bytes. Setting 65001 for steps (the #144 fix) fixes this too.
- Duplicate check: #144 (same root cause, no masking impact). Searched "mask code page", "secret unicode",
  "mask encoding". Suggest a comment on #144 that raises its severity (secret leak). A new issue only if the
  orchestrator wants the security side tracked alone.

## Comment candidates

- #32: an annotation command line keeps the `%`-escaped form of a secret in the lci log. `@actions/core`
  `core.error(msg)` writes `%` as `%25`. Secret `YJ_PCT2` = `yj%pct-5`, step `echo "::error::err [${V//%/%25}]"`
  (`fixtures/yj-min-annot-pct`, run https://github.com/sankalphs/lci-difftest/actions/runs/47829283455).
  GitHub log: `##[error]err [***]`, `DIFF::urlform=[***]`. lci log: `::error::err [yj%25pct-5]`,
  `DIFF::urlform=[yj%25pct-5]`. The annotation in `result.json` is masked (`err [***]`): `annotation.go:155` masks
  again after unescaping. The log line keeps the raw command text (`output.go:358`). This is the URL-escaped form
  of #32 ("also applies to secrets"), now through a common toolkit path.
- #144: finding 2 (secret leak through the OEM code page). Python with the default stdout encoding (cp1252)
  leaks a Latin-1 secret on GitHub too (`pyd_lat`, `pwc_lat` match), so that part is not an lci gap.
- #99: `Skip output 'o_plain' since it may contain secret.` warnings are missing in lci again (`yj-sec`). ZP already
  noted this; no new comment is needed.

## Checked and matching

All on GitHub runs https://github.com/sankalphs/lci-difftest/actions/runs/47827483158 and 47827483256 (`yj-sec`),
47827495905 (`yj-short`) and 47827503504 (`yj-amask`), and lci on Windows and WSL:

- Secret values with spaces, `"`, `'`, `$HOME$1`, backslashes, Latin-1 (`ä ö ñ`), CJK, a JSON object, `%25`/`%3A`
  text, a substring of a longer word (`xx***yy`), CRLF and LF multi-line values (each line masked), and
  `${{ secrets.X }}` written into the script: all `***` on both sides in bash steps, on stdout and on whole stderr
  lines (Windows pwsh/cmd: finding 2).
- 1-, 2- and 3-character repo secrets (`~`, `Jw`, `Wyk`) are masked on both sides (`[a***b]`). Masking is
  case-sensitive on both sides (`xjwy` stays).
- Step names with secrets (`"`, Latin-1, CJK, `\`), step outputs with secrets read in a later step, job outputs that
  hold secrets (dropped on both sides), child process output and the environment (`env | grep`).
- Annotation messages with secrets (`::error::`, `::warning::`, `::notice::`, CJK): masked on both sides.
- `::add-mask::`: earlier lines stay unmasked on both sides; whole-line add-mask on stderr; a value with `::`; a
  `%0D%0A` value (each part); a Latin-1 value also printed later by pwsh; a 100 003-character value; a value near the
  64 KiB line cut (`BNDLINE`, masked in one piece) and a 70 003-character value in a line; masks in later steps and in
  a dynamic step name; not in a later job. The `::add-mask::` output line is not in either log (GitHub's `Run` script
  header shows the literal `echo "::add-mask::yj-am-late-1"` source; lci has no script header, ADR design).
- Node action (`node20`, local): `::add-mask::` from `main` on stdout and on stderr masks the rest of `main`, its `post`
  and later steps on both sides. A local action's `pre` does not run on GitHub or in lci (`nd_pre_in_main` unmasked on
  both).
- Error text without quoting: a `fromJSON` error (both show only `y`), `format` with a bad format string (`***` on
  both), a missing `working-directory` (`***` on both), `GITHUB_ENV`/`GITHUB_OUTPUT` errors (lci shows no value;
  GitHub `***`), a GITHUB_ENV name with `"` and `\` (accepted on both).
- `continue-on-error: ${{ secrets.X }}` with a string value: both run the step and give no error.
- State directory scan (`python findings/yj_gen.py scan <work>/.git/lci`, raw value, each line, `\"`/`\\` form): no
  hit in Windows and WSL `.git/lci` except finding 1 (step logs; `result.json` holds the same text JSON-encoded).

## Ruled out (not reported)

- Annotation `title=` and `file=` with a secret: GitHub keeps them unmasked (`t-yj"esc\q-22`,
  `f-yj-plain-4471.txt`); lci writes `t-***`, `f-***.txt`. lci is safer. ZP noted the title case.
- Annotation text with `%25` in the secret value itself (`YJ_PCT` = `yj%25pct%3Ax`, `::notice::ann-pct [...]`):
  GitHub unescapes and then masks, so the message `yj%pct%3Ax` is not masked. lci masks the raw line, so it writes
  `***`. lci is safer.
- Multi-line secret in an annotation via `%0A`: GitHub `ann-multi [***]`, lci `ann-multi [***\n***\n***]`. Both
  masked; only the number of `***` differs (low; related to #240).
- `secrets.GITHUB_TOKEN` / `github.token`: ADR 0034 and #272. Not printed.
- `secrets` in `if:`, job `name:`, missing secrets, name case, composite add-mask, add-mask in other jobs, empty
  add-mask: ZP covered these.

## Not covered

- `toJSON(secrets)`: forbidden in harness fixtures (it makes the GitHub run `action_required`; BRIEF).
- GitHub step summary text: it is not in `gh run view --log`, and `/summary_raw` gives 404 without a login. lci writes
  `summary-*.md` with each secret masked (`summary multi [***]` for a multi-line value).
- `::add-mask::` near or over 1 MiB (#242): a line of about 1 MB stops GitHub jobs (`findings/h.md`).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| yj-sec | MATCH (annotations: ruled out; Skip output warnings #99) | 1 diff `e_hash` (#276); logs: finding 1 |
| yj-short | MATCH | MATCH |
| yj-amask | MATCH | MATCH |
| yj-min-qerr | MATCH (markers); logs/result.json: finding 1 | MATCH (markers); logs/result.json: finding 1 |
| yj-min-cp437 | 3 diffs + `cp` (finding 2; #144) | (windows-only job) |
| yj-min-annot-pct | 1 diff `urlform` (#32) | 1 diff `urlform` (#32) |

Logs: `findings/out_yj_1.log`, `findings/out_yj_2.log`, `findings/out_yj_3.log`.
