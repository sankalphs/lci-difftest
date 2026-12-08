# Findings vl: derived forms of secrets and built-in regex masks

lci `0.0.0-dev+5b2d0a9` (installed) on Windows and in WSL Ubuntu-26.04. For triage, a scratch build of lci main
`42337d37` (not installed; `go build` into the session scratch dir, deleted after) ran the same clones with
`harness/local.py` (`LCI=<scratch binary>`). GitHub runner version: 2.338.2.

5b2d0a9 has none of the masking fixes on main (#32 encoders `885d39f6`, #174, #240, #345, #358, #144 code page). So
every encoder diff on 5b2d0a9 is #32 (closed). main matches GitHub on all of them (see "Checked and matching").

Secrets: dummy repo secrets on sankalphs/lci-difftest, created 2026-12-08 and deleted at the end: VL_B0 VL_B1 VL_B2
VL_URL VL_JSON VL_XML VL_AMP VL_AMPP VL_DQ VL_SQ VL_CASE VL_ML VL_LONG VL_UNI VL_S1 VL_S2 VL_S3 VL_W (values in
`findings/vl_gen.py`, all fake). lci got the same values from `--secret-file ../vl-enc.env` / `../vl-short.env` in
the harness work dir (outside the repo, not committed, deleted). A `lens` step printed length + hash of every value:
equal on GitHub and on both lci hosts. `python findings/vl_gen.py write|envfiles|setsecrets|delsecrets|delenv`.

## 1. GitHub masks credential patterns without a secret (URL `user:pass@`, `ghp_`/`gho_`/`ghs_`/`ghu_`/`ghr_`/`npm_` tokens, `v1.<40 hex>`, JWT, `Bearer`); lci prints them and passes job outputs that hold them

- OS: both. lci 5b2d0a9 and main 42337d37 (same result). Severity: medium. The text is only fake-looking test data
  here, but a real token or a clone URL with a password goes readable into the lci step log and the `result.json`
  annotation messages (checked: installed lci on a clone of `fx/vl-min-rx` wrote
  `"message": "ann tok ghp_aB3d..."` and the raw `::warning::` line in the step log). The `lci run --json` failure tail
  is inferred (no step failed here); it is cut from the same log. Step names stay raw on 5b2d0a9 and main
  (`main-*-vl-min-rx.json`: `name https://vlu:vlNamePw@h.invalid`). Also a behavior difference: GitHub drops a job output that matches a pattern
  (`##[warning]Skip output 'o_url' since it may contain secret.`); lci passes it to `needs.*.outputs`.
- #512 reports only `pwd=` / `password=` (log text). This is the same mechanism (the runner's built-in regex masks)
  with more patterns, and it adds step names, annotations, stderr and job outputs.
- Minimal workflow: `fixtures/vl-min-rx` (branch `fx/vl-min-rx`), no secrets, no variables. Token strings are built
  at run time from parts (fake random alnum).

```yaml
name: rxmin
on: push
jobs:
  prod:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    outputs:
      o_url: ${{ steps.s.outputs.o_url }}
      o_tok: ${{ steps.s.outputs.o_tok }}
      o_pw: ${{ steps.s.outputs.o_pw }}
      o_plain: ${{ steps.s.outputs.o_plain }}
    steps:
      - uses: actions/checkout@v4
      - id: s
        shell: bash
        run: python rx.py    # prints DIFF::url=[https://vluser:vlP4ss-x9@example.invalid/path], ghp_<36>, npm_<36>,
                             # a JWT, "Bearer ...", "password=..." on stdout and stderr, two ::warning:: lines,
                             # and writes o_url / o_tok / o_pw / o_plain to GITHUB_OUTPUT
      - name: ${{ format('name {0}{1}', 'https://vlu:vlNamePw', '@h.invalid') }}
        shell: bash
        env:
          U: ${{ steps.s.outputs.o_url }}
        run: echo "DIFF::step_url_len=${#U}"
  cons:
    needs: prod
    runs-on: ubuntu-latest
    steps:
      - env:
          O_URL: ${{ needs.prod.outputs.o_url }}
          O_TOK: ${{ needs.prod.outputs.o_tok }}
          O_PW: ${{ needs.prod.outputs.o_pw }}
          O_PLAIN: ${{ needs.prod.outputs.o_plain }}
        run: |
          for n in O_URL O_TOK O_PW O_PLAIN; do
            v="${!n}"; echo "DIFF::needs_len_$n=${#v}"
          done
```

- Steps: `python harness/difftest.py all vl-min-rx`, or in a clone of `fx/vl-min-rx`: `lci run --json --no-cache`, then
  read the step logs.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/48091892019, both OSes; stdout and stderr
  the same):
  - `DIFF::url=[***example.invalid/path]` (the whole `scheme://user:pass@` is masked), `ghp=[***]`, `npm=[***]`,
    `jwt=[*** tail]`, `bearer=[*** tail]`, `pw=[*** tail]`.
  - Annotations: `##[warning]ann url ***example.invalid/path`, `##[warning]ann tok ***`.
  - Step name in the UI/API: `name ***h.invalid`.
  - `step_url_len=45` (a step output in the same job passes), but `needs_len_O_URL=0`, `O_TOK=0`, `O_PW=0`,
    `O_PLAIN=8`, with `Skip output 'o_url'|'o_tok'|'o_pw' since it may contain secret.` warnings.
- Actual (lci 5b2d0a9 and main, Windows and WSL): every value is printed as is (log lines, stderr, annotation text,
  step name `name https://vlu:vlNamePw@h.invalid`); `needs_len_O_URL=45`, `O_TOK=40`, `O_PW=21`, `O_PLAIN=8`.
- Pattern rules seen on GitHub (`fixtures/vl-rx`, run https://github.com/sankalphs/lci-difftest/actions/runs/48091282246,
  same on both OSes):
  - URL credentials: masked from the scheme to `@` for `https`, `http`, `git+https`, `ftp`, `redis`, a `%40` in the
    password, and `x-access-token:<tok>@github.com`. Not masked: no password (`https://u@h`), empty user
    (`https://:tok@h`), no scheme (`u:p@h`).
  - Masked to `***`: `ghp_`, `gho_`, `ghs_`, `ghu_`, `ghr_` + 36 alnum, `npm_` + 36 alnum, `v1.` + 40 hex.
    Not masked: `github_pat_` + 22 + `_` + 59 (fake, maybe a checksum or charset test), `AKIA...`, `xoxb-...`, Azure
    SAS `sig=`, `AccountKey=`, `Authorization: Basic ...`, `api_key=`, `client_secret=`, `token=`.
  - JWT (`eyJ...` `.` `eyJ...` `.` sig) and `Bearer <tok>`: masked from the start to the next blank, or to the end of
    the line (`[***` ate the closing `]`).
  - `pwd=` / `password=` (#512): see the comment candidate below.
- Likely cause: lci's masker (`internal/runner/output.go`, `masker.ranges`) matches only registered values with
  `strings.Index`; there are no pattern masks (`git grep -i "password\|ghp_\|eyJ" -- internal` at 42337d37: only
  docker login, the workflow schema and `stripPassword` in `internal/fetch`). Job outputs are dropped only when they
  hold a registered value (ADR 0033). GitHub's runner adds built-in regex masks to its SecretMasker (inference from
  the results).
- ADR check: `grep -i "pwd=\|password=\|regex.*mask\|mask.*regex\|mask.*pattern\|pattern.*mask"` over
  `docs/decisions/*.md` (42337d37): no hit. ADR 0034 documents only "an encoded form is not masked" (now fixed, #32).
  So this is not a documented gap.
- Duplicate check: `gh issue list -R sankalphs/lci --state all --search "jwt OR token mask OR url credentials OR ghp_"`
  and `"mask"` on Sathvikar01/lci: only #512 (pwd=/password= in logs). Sathvikar01/lci#527 is about lci's own git
  error text (`MaskURLs`), not step output. Suggest a new issue that references #512, or widen #512 with a comment
  (the orchestrator decides).


## Fixtures

| fixture | windows | linux |
|---|---|---|
| vl-enc | 5b2d0a9: 59 marker diffs (#32); main: MATCH except `uni_json_ascii` (ruled out) | 5b2d0a9: 59 + 4 needs diffs (#32); main: same as Windows |
| vl-short | 5b2d0a9: 10 diffs (#32); main: MATCH | same |
| vl-rx | 27 diffs (finding 1, #512), 5b2d0a9 and main | same |
| vl-min-rx | 12 diffs (finding 1) | 12 + 3 needs diffs (finding 1) |

GitHub runs: vl-enc 48091262453 and 48091262001 (enc.yml, outs.yml), vl-short 48091271662, vl-rx 48091282246,
vl-min-rx 48091892019. Logs: `findings/out_vl_1.log`, `findings/out_vl_2.log`.

## Comment candidates

- **#512** more rules for `pwd=` / `password=` (`fixtures/vl-rx`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48091282246, both OSes; lci 5b2d0a9 and main print all of
  them as is). Masked: `PASSWORD=x;Server=y` -> `***;Server=y`, `pwd=x;uid=sa` -> `***;uid=sa`, `password=x and more`
  -> `*** and more`, `...;User ID=sa;Password=x;Encrypt=true` -> `...;User ID=sa;***;Encrypt=true`,
  `password="vl dq pw";x=1` -> `***;x=1` (a double-quoted value with blanks is one value), `password=x&user=bob` ->
  `***` to the end (`&` does not end the value), `PassWord=x`, `x password=a`, `pass:password=abc` -> `pass:***`.
  Not masked: `Password: x`, `"password":"x"`, `db_password=x`, `user_pwd=x`, `password='x y'`, `--password x`,
  `pwd=;next` (empty value). The value ends at `;` or a blank. A job output that holds `password=x` is dropped on
  GitHub (`Skip output 'o_pw' ...`, run 48091892019) and passed by lci (finding 1).

## Notes

- Builds: installed lci 5b2d0a9 (harness, Windows and WSL). Triage build: lci main 42337d37 from the clean
  `D:\Coding\lci` checkout, `go build -p 2` into the session scratch dir (Windows exe and a linux/amd64 binary for WSL),
  run with `harness/local.py` and `LCI=<binary>`; not installed; deleted after. The checkout stayed clean.
- GitHub runner 2.338.2 on both OSes.
- On 5b2d0a9 every encoder diff is #32 (closed). On main all encoder rows match GitHub. So no new encoder finding.
- `--secret-file ../vl-<fixture>.env` in `difftest.json` `lci_args` resolves against the clone cwd, so one file in each
  harness work base (`%TEMP%\lci-difftest-work`, WSL `~/difftest-work`) served both hosts. `--secret NAME` was not used
  (#446).
- Kept for repro: branches `fx/vl-enc`, `fx/vl-short`, `fx/vl-rx`, `fx/vl-min-rx`. vl-enc and vl-short need the
  `VL_*` secrets again: `python findings/vl_gen.py setsecrets` and `envfiles`, then `delsecrets` and `delenv`.

## Checked and matching

GitHub runs 48091262453/48091262001 (`vl-enc`) and 48091271662 (`vl-short`). "main" is lci 42337d37; on 5b2d0a9 every
form that GitHub masks leaks (#32).

- GitHub (and main) mask the base64 forms only when the secret starts on a 3-byte boundary after the prefix and
  the text ends with the secret or the secret ends on a 3-byte boundary:
  - Masked: base64 of the secret alone for 12, 13 and 14 bytes (`***`); after a 1-, 2-, 3-byte or `vluser:` prefix
    (`YXZs***`, `YWJ2***`, `YWJj***`, `dmx1c2VyOnZs***`); with a suffix when prefix + secret is a multiple of 3 bytes
    (`b0_b64nl` `***Cg==`, `b0_sfx` `***IXRhaWw=`, `b0_pre3sfx`, `b1_pre2sfx`, `b2_pre1sfx`, `b2_pre7sfx`);
    `printf '%s' "$S" | base64` (13 bytes); `b0_nopad` (12 bytes: no padding anyway).
  - Not masked on any side: a suffix in the other cases (`b1_b64nl` `dmxCMT4/azdacjJ4Vwo=`, `b2_b64nl`, `b1_sfx`,
    `b2_sfx`, `b0_pre1sfx`, `b0_pre2sfx`, `b0_pre7sfx`, `b1_pre1sfx`, `b1_pre3sfx`, `b1_pre7sfx`, `b2_pre2sfx`,
    `b2_pre3sfx`); `echo "$S" | base64` of the 13-byte secret; base64 without padding of 13/14 bytes (`b1_nopad`,
    `b2_nopad`); a 70-byte secret's base64 wrapped at 76 columns and its `\n` form (`long_b64nl`); base64url,
    base32, hex, reversed, upper/lower/title case; base64 of a Latin-1 encoding.
  - So `echo "$TOKEN" | base64` is readable on GitHub for 2 of 3 lengths. lci main does the same.
- URL forms: masked: `Uri.EscapeDataString` form (`%20`, `%2B`, upper hex; Python `quote(v, safe="-_.!~*'()")` gives
  the same text here), UTF-8 percent form of a non-ASCII value. Not masked: `quote_plus` (`+` for a blank), lower-case
  hex, `/` left unescaped, `printf %q` (`vl\ url+p/q\?r\&s=t%u`).
- JSON forms: masked: `\"`, `\\`, `\t` escape, the value in quotes, `toJSON(secrets.X)` (also multi-line, XML-ish and
  non-ASCII values: `"***"`). Not masked: `\/`, `\u0009` for a tab, `<TAB>` replaced text, `$'...'` of `printf %q`,
  `\u00e9` ASCII escape of a non-ASCII value (main masks it: ruled out).
- XML: `SecurityElement.Escape` form masked; `&#NN;` numeric and `&#x27;` (`html.escape`) forms not masked.
- Command-line `\"` form and expression `''` form masked; shell `'"'"'` and PowerShell `` `' `` forms not masked.
- `&` values (PowerShell encoders): masked on GitHub and main: `vlprefix&` (up to and with `&`), `vlsuffix9` (after
  `&`), `vlpre6x&+` (up to and with `&+`), `vlpost6` (after `&+` and the next character). Not masked on any side:
  `vlprefix` and `vlpre6x` (without `&`), `vlpre6x&`, `lsuffix9`, `suffix9`.
- `"vlquoted-123"`: the value without its quotes is masked.
- Multi-line secret: each line, the lines joined by ` | `, CRLF output, JSON/URL/base64 of the whole value, and the
  CRLF base64 (`***DQp2bC1tbC1iYmINCnZs***`) are masked on GitHub and main.
- `::add-mask::` values: the same encoders as secrets (base64 alone, with a 1-byte prefix, `\n` suffix when aligned,
  URL, JSON, XML, `\"`); upper case not masked. Masks stay for later steps.
- Short secrets (`^`, `}{`, `k9v`) and a common word (`build`): raw value masked inside other words
  (`re*** ***ing ***er Build BUILD`), case-sensitive (`K9V`, `BUILD` stay; `^`/`}{` have no case); base64 alone and the
  shifted forms of `build` (`dWlsZA==`, `aWxk`, also the plain text `aWxk`) masked; `\n` and 1-byte-prefix forms
  masked only when aligned (`x2_b64nl` `***Cg==`, `x2_pre1` `YWs5***`, `x3_pre1` `YWJ1***`; `Xgo=`, `YV4=`, `fXsK`,
  `YX17`, `YnVpbGQK` stay).
- Job outputs (`outs.yml`): the raw secret, base64 alone, prefixed base64, URL and JSON forms are dropped on GitHub
  and main (`needs` length 0); the unaligned `\n` base64 form (20), upper case (13), a 4-char part and a plain value
  pass on all sides. 5b2d0a9 passes the encoded ones (#32). Step outputs in the same job pass on all sides.
- Env dump by name only (`env | cut -d= -f1 | grep ^VL_`): the same names on all sides.

## Ruled out

- lci main masks the ASCII-escaped JSON form of a non-ASCII secret (`vl-caf\u00e9-\u00fc8`); GitHub does not. It comes
  from the Go `%+q` forms that main registers for #345. lci is safer; not a leak.
- All 5b2d0a9 encoder diffs: #32 (closed, fixed on main by `885d39f6`). Not repeated.

## Not compared

- `GITHUB_STEP_SUMMARY`: not in `gh run view --log` (YJ notes the same). Secrets in a job name: both refuse at load
  (ZP). Error text of failing steps: #345, #346 (YJ). Leading and trailing blanks in a secret: #174 (fixed on main), not
  rerun.
