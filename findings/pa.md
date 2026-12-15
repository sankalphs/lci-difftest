# PA: on.push filter patterns against non-ASCII names, classes and refused forms (lci main 138b83f2 vs GitHub Actions)

lci version: Windows `lci` and WSL `~/.local/bin/lci` = `0.0.0-dev+138b83f2`. `internal/workflow/filter.go`, `filterlist.go` and
`internal/git/git.go` are the same on main e363bbc7 (`git diff --stat 138b83f2 e363bbc7 -- <those files>` is empty), so the results hold on newest main.

Method: `findings/pa_gen.py` writes the fixtures (one workflow per pattern, one ubuntu job with one echo, plus `ctl.yml` without a filter).
`findings/pa_tool.py all <fx>` runs the steps of `findings/xm_tool.py` one after the other: it pushes a `[skip ci]` base commit to
`fx/<fx>-base` and one commit per measured ref, runs `lci plan --json` on Windows and in WSL in a clone where the measured branch is an
unpushed local branch (diff base = the base commit, as on GitHub), lists the GitHub runs of each SHA (failed run with 0 jobs = refused file),
and writes `out/<fx>/xm-report.md`. GitHub refusal texts come from the run pages. All fx/pa-* branches and pa-* tags are deleted after the test;
the run URLs stay valid.

## 1. Filter patterns with a class member that is not an ASCII letter or digit (`[^/]`, `[_]`, `[0-9.]`, `[a-]`, `[^]`) run in lci; GitHub refuses the file

- OS: both (Windows and WSL give the same plan).
- Minimal fixture: `pa-min-cls` (branch `fx/pa-min-cls-p`, SHA 4a6c117af84b5ff07366a43a490ffa6bff85f7d1; the push adds `m1/x.txt`,
  `m2/_x.txt`, `m3/v1.txt`, `m4/-.txt`, `m7/x.txt`). Wider fixtures: `pa-uni`, `pa-ref2`.

```yaml
# one workflow per pattern; each job: runs-on: ubuntu-latest, one `run: echo`
on:
  push:
    paths: ['m1/[^/].txt']          # also 'm2/[_]x.txt', 'm3/v[0-9.].txt', 'm4/[a-].txt'
    # branches: ['fx/pa-min-cls[-_]p']
```

- Expected (GitHub): each file is refused on the push: a failed run with no jobs and the annotation
  `push event contained invalid paths patterns: <pattern>` (`invalid branches patterns` for the branch filter).
  Runs (`https://github.com/sankalphs/lci-difftest/actions/runs/<id>`):

  | pattern | GitHub run (failure, 0 jobs) and annotation | lci plan (both hosts) |
  |---|---|---|
  | `m1/[^/].txt` | 49489368995 `contained invalid paths patterns: m1/[^/].txt` | `match`, job runs green |
  | `m2/[_]x.txt` | 49489358338 `... m2/[_]x.txt` | `match` |
  | `m3/v[0-9.].txt` | 49489363723 `... m3/v[0-9.].txt` | `match` |
  | `m4/[a-].txt` | 49489361955 `... m4/[a-].txt` | `match` |
  | branches `fx/pa-min-cls[-_]p` | 49489360289 `contained invalid branches patterns: fx/pa-min-cls[-_]p` | `match` |
  | control `m7/[a-z0-9].txt` | ran: 49489371219 | `match` |
  | control `ctl.yml` | ran: 49489371249 | `none` |

  The same on the earlier pushes (`pa-uni`, `pa-ref2`), each refused on GitHub with 0 jobs:
  `[a-]` 49485050048, `[-a]` 49485051937, `[^]` 49485053552 (lci: `unknown`, runs), `a[/]b` 49485055160, `[^/]` 49487809830,
  `[a/b]` 49487800499, `[-]` 49487815323, `[^-a]` 49487817112, `[a-c-]` 49487822510, `[.]` 49487820614, `[*]` 49487804475 and
  `[?]` 49487811566 (lci: `no-match`, skipped with no error), `[+]` 49487830092, `[ ]` 49487802343, `[^^]` 49487808170,
  `[a^]` 49487813362, branches `fx/pa-r2[a-]` 49487826220, tags `pa-[/]` 49487824434 (`contained invalid tags patterns: pa-[/]`, refused
  on a branch push). Classes GitHub accepts (ran, same as lci): `[^a]`, `[^x]` (also against `/`), `[A-z]`, `[ab]+`, `[a-z0-9]`, `[^a-z]`.
  So GitHub accepts a class only when its members are ASCII letters, digits and ranges between them, with an optional leading `^`.
- Actual (lci, both hosts): no `config.workflow_invalid`. The classes compile as Go regexp classes and match, so the workflow runs
  green; `[^]` is `unknown` ("is not a valid filter pattern") and runs; `[*]`/`[?]` give `no-match`. `lci run --json --parallel 1 --no-cache`
  in WSL on `fx/pa-min-cls-p` as an unpushed branch: exit 0, `ok: true`, jobs `m_negslash`, `m_us`, `m_dotdig`, `m_dashend`,
  `m_br_cls` all `success` (GitHub: 5 failed runs).
- Repro (local, no GitHub refs needed; checked on Windows):
  ```sh
  git init -q -b main r && cd r && mkdir -p .github/workflows
  printf "on:\n  push:\n    paths: ['m1/[^/].txt']\njobs:\n  j:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ran\n" > .github/workflows/m1.yml
  git add . && git commit -qm base
  git clone -q --bare . ../origin.git && git remote add origin ../origin.git && git fetch -q origin
  git checkout -q -b feat && mkdir m1 && echo x > m1/x.txt && git add . && git commit -qm change
  lci plan --json    # m1.yml: filter "match", "paths: m1/x.txt matches"; no error
  ```
  Pushing the same file to GitHub gives a failed run with `contained invalid paths patterns: m1/[^/].txt`. The same with `m4/[a-].txt` (`match`).
- Likely cause: `internal/workflow/filterlist.go:61` (`classError`) refuses only non-ASCII, `\`, `[`, a leading `!`, an empty body and a
  reversed range; punctuation members (`/ _ . - * ? + ^` and space) and a body of only `^` pass, and `compileGlob`
  (`internal/workflow/filter.go:385-390`) copies the class into the Go regexp.
- Effect: a false green. GitHub fails the workflow on every push (also when the filter does not apply to the push), while lci runs its jobs.
  `[^/]`, `[._-]`, `[0-9.]` are plausible in real filters.
- Not "(main only)": a Windows build of 5b2d0a9 (`lci plan --json` on the same build repos with `findings/xm_plan.py`) gives the same
  `match`/`unknown`/`no-match` for every pattern here; no pattern was refused by 5b2d0a9 either.
- Duplicate check: #171 (closed 2026-12-07) listed `[!ab]`, non-ASCII in a class, `[\]c]`, `[z-a]`, `[]`, unterminated `[`, `c??`, a trailing
  `\`; its comments added `***`, `*+`, `**+`, `++`, `+?`, `?+`, `*?`, `[[:alpha:]]`, `[\d]`. Its fix (`classError`, `patternError`) does
  not refuse the forms here, and none is listed there. #653 (open) is about `\` escapes only. Sathvikar01/lci#553 (closed) is about `\]`
  and a trailing `\`. No other match (`class`, `invalid paths patterns`, `bracket`) on sankalphs/lci or Sathvikar01/lci.
- Severity: medium-low.

## 2. (low) `?` or `+` right after `**/` (`docs/**/?x.md`, `docs/**/+x.md`): GitHub refuses the file; lci skips it (`?`) or runs it as unknown (`+`)

- OS: both.
- Minimal fixture: `pa-min-cls` (workflow `m_dsq`; the push adds `m5/q.txt`). Also `pa-uni` (`dsq_q`, `dsq_plus`), `pa-ref2` (`br_dsq`).

```yaml
on:
  push:
    paths: ['m5/**/?x.txt']      # pa-uni: 'pp/**/+zz.txt';  pa-ref2: branches: ['fx/**/?x']
```

- Expected (GitHub): the file is refused, failed run with 0 jobs: `m5/**/?x.txt` https://github.com/sankalphs/lci-difftest/actions/runs/49489365355
  (`contained invalid paths patterns: m5/**/?x.txt`), `pq/**/?zz.txt` https://github.com/sankalphs/lci-difftest/actions/runs/49485047095,
  `pp/**/+zz.txt` https://github.com/sankalphs/lci-difftest/actions/runs/49485056705, branches `fx/**/?x`
  https://github.com/sankalphs/lci-difftest/actions/runs/49487818860 (`contained invalid branches patterns: fx/**/?x`).
  `?`/`+` after a plain `/` are accepted and match as lci: `r6/*/?x.txt`, `r7/a/?x.txt`, `r8/a/+x.txt` ran (49487833041, 49487833050, 49487833046).
- Actual (lci, both hosts): no error. `**/?x` is `no-match` (skipped silently, also `fx/**/?x` on the branch); `**/+zz` is `unknown`
  ("pp/**/+zz.txt is not a valid filter pattern") and the workflow runs.
- Repro: as in the class finding above, with `paths: ['m5/**/?x.txt']` and a commit that adds `m5/q.txt`: `lci plan --json` gives
  `no-match`, "paths: no changed file matches [m5/**/?x.txt]" (checked on Windows), no error.
- Likely cause: `patternError` (`internal/workflow/filterlist.go:45-49`) resets the quantifier state on `/`, so `?`/`+` after `**/` pass.
  `compileGlob` (`internal/workflow/filter.go:371-376`) writes `**/` as `.*/?`, so the pattern becomes `.*/??` (a lazy `?`, valid in Go) or
  `.*/?+` (invalid in Go, so `unknown`). GitHub treats `**/` as one wildcard and refuses a quantifier after it, as it refuses `**+`.
- Not "(main only)": 5b2d0a9 gives the same (`no-match` / `unknown`).
- Duplicate check: #171 and its comments list `*+`, `**+`, `*?` (fixed), not `**/?` or `**/+`. No match on Sathvikar01/lci.
- Severity: low (a rare pattern; the `+` form gives an extra local run, the `?` form a false green).

## Fixtures

| fixture | refs | windows | linux |
|---|---|---|---|
| pa-uni (49 workflows) | fx/pa-uni-p | 8 diffs: refused class forms, `**/?`/`**/+`, `\x{32}` and `\é` (#653 comment) | same |
| pa-ubr (9 workflows) | fx/pa-ubr-é1, fx/pa-ubr-٣, fx/pa-ubr-K (Kelvin sign), tag pa-ubr-é1 | MATCH | MATCH |
| pa-ord (6 workflows) | fx/pa-ord-case, fx/pa-ord-u16 (3001 files each) | MATCH | MATCH |
| pa-ref2 (28 workflows) | fx/pa-ref2-p | 16 diffs: refused class forms, `fx/**/?x`, `fx/pa-\é` (#653 comment); `**+` refused by both | same |
| pa-min-cls (8 workflows) | fx/pa-min-cls-p | 7 diffs: the two findings above and `\é` | same |
| pa-fold (6 workflows) | fx/pa-fold-ß | MATCH | MATCH |

## Comment candidates

- **#653** (checked on main 138b83f2; filter code unchanged on e363bbc7): two more escape forms that GitHub refuses are not refused by lci.
  `paths: ['e1/\x{32}.txt']` (brace hex form): GitHub fails the run with `contained invalid paths patterns: e1/\x{32}.txt`
  (https://github.com/sankalphs/lci-difftest/actions/runs/49485048772, 0 jobs); lci plans it `unknown` ("is not a valid filter pattern") and
  runs it (5b2d0a9: `no-match`). `\` before a non-ASCII character: `paths: ['m6/\é.txt']` is refused by GitHub
  (https://github.com/sankalphs/lci-difftest/actions/runs/49489367278, `contained invalid paths patterns: m6/\é.txt`; also `ee/\é.txt`
  https://github.com/sankalphs/lci-difftest/actions/runs/49485058097 and `branches: ['fx/pa-\é']`
  https://github.com/sankalphs/lci-difftest/actions/runs/49487806454), while lci reads `\é` as a literal `é`, matches `m6/é.txt` and runs
  the job green (`lci run --json` exit 0, `ok: true`, both hosts plan `match`). `\` before ASCII punctuation is accepted by GitHub and
  matches the literal character, as in lci (`\_`, `\ `, `\-`, `\/`, `\~`, `\#`). Fixtures `pa-uni` (`esc_xbrace`, `esc_e`), `pa-min-cls`
  (`m_esce`). Cause: `compileGlob` (`internal/workflow/filter.go:391-406`) keeps `\x` and quotes the next byte `{`, so the Go regexp gets
  `\x\{32\}`, which does not compile (`unknown`); for `\é` it quotes the first byte of `é` and the pattern means a literal `é`.
  `patternError` has no escape rule.

## Notes

- The class finding could also go to #171 as a comment (same area, closed); it is written as a finding because none of its forms is in
  #171 and the #171 fix (a refusal list) does not cover them, as #653 was handled for escapes. The `**/?` finding is the same choice.
- Not tested: the `workflow_run` `workflows:` name filter (the only case fold in `filter.go`, `matchWorkflowName`); it needs workflow files
  on the default branch. `pull_request` filters: lci uses the same `Glob`/`patternError` code; GitHub refused `on: pull_request` files with
  bad patterns on push too (zo.md), so no PR was opened. Linux-only file names (tab, newline, trailing space, NEL) were not pushed.
- GitHub's filter regex is ASCII-only for `\w`, `\d`, `\s`, `\b` and reads a class and `?`/`+` per code point (an astral character is one
  character), the same as Go's regexp. So the Unicode angle gives no difference.

## Checked and matching

All on both hosts, `lci plan --json`, GitHub runs listed per SHA (`out/pa-*/xm-gh.json`).
- Escape classes against non-ASCII names (`pa-uni`, one directory per case): `\w` does not match `é`, `ß`, Kelvin sign, `٣` (U+0663),
  U+203F, a combining U+0301; `\W` matches `é` and a whole emoji; `\W\W` does not match one emoji; `\d` does not match `٣` or fullwidth
  `１`; `\D` matches `٣`; `\s` does not match NBSP, U+2003, U+3000, U+FEFF; `\S` matches NBSP; `\bé` and `x\Bé` do not match; `\bx`
  matches. Branches (`pa-ubr`): `fx/pa-ubr-\w1` / `\bé1` do not match `fx/pa-ubr-é1`, `\W1` does; `\d` does not match `fx/pa-ubr-٣`, `\D`
  does (also the Kelvin-sign branch); `\w` does not match the Kelvin sign. Tag `pa-ubr-é1`: `tags: ['pa-ubr-\w1']`, `['pa-ubr-\bé1']` no run.
- Classes against non-ASCII: `[^a]` matches `😀` (one code point), `[^a][^a]` does not; `[^x]` matches `/` (`cn/a[^x]b.txt`); `[a-z]` does not
  match `é`, `[^a-z]` does (paths and branch `fx/pa-fold-ß`).
- Unicode case: `k` vs Kelvin sign, `ss` vs `ß`, `s` vs `ſ`, `é` vs `É` (paths), `fx/pa-ubr-k` vs the Kelvin-sign branch, `fx/pa-fold-ss`
  vs `fx/pa-fold-ß`: no match on either side (GitHub filters are case-sensitive; lci has no fold for push filters).
- Escapes accepted by both and matching: `\A` at the start, `\z` at the end, `\_`, `\ `, `\-`, `\/`, `\~`, `\#`, `a\.?x` (`?` after an escape),
  `(a)?x` (parentheses literal), `\[x]` and `\[x\]` against a directory named `[x]`, `x]` (literal `]`), `\!pa.txt` against a root file `!pa.txt`.
  `[x]/a.txt` does not match the directory `[x]` on either side. `e2/a\12.txt` (octal) no run on either side (GitHub accepts it).
  `r34/**+x.txt` refused by both.
- `!` alone: `paths: ['!']` no run on either side, not refused; `paths: ['bt/**', '!']` runs on both.
- Trailing NBSP in a pattern (`nb/x.txt` + U+00A0) is not trimmed on either side (no run).
- The 3000-file cut uses byte order of the paths on GitHub, as `git diff` in lci: `B.txt` + 3000 `a/f*.txt` (case-folded order would put
  `B.txt` last): `B.txt` and `a/f0000.txt` ran, `a/f2999.txt` (file 3001) did not
  (https://github.com/sankalphs/lci-difftest/actions/runs/49485303307, 49485303182). `😀.txt` + 3000 `ｚ/f*.txt` (UTF-16 order would put the
  emoji first): `ｚ/f0000.txt` and `ｚ/f2999.txt` ran, `😀.txt` (byte order: last, file 3001) did not (49485319139, 49485319207). lci the same.

## Ruled out

Already measured by earlier rounds (not pushed again): `é` and emoji in branch/tag/path names, NFC vs NFD (no normalization), ASCII case,
`*` against `/`, `**` at start/middle/end and `**/` without a boundary (#255), `!` order, trailing `/`, leading `./` and `/`, leading/trailing
spaces in branch patterns, spaces and unicode in paths, `+` and `?` after an emoji (`fx/xm-😀?x`, `fx/xm-😀+`), `[!x]` and non-ASCII in a
class (#171), `\d`/`\w`/`\x31` (#257), refused escapes `\1`/`\q`/`\u`/`\p` (#653), rename (old and new path), delete, chmod, the
3000-file limit and 301 files: xm.md, zl.md, vx.md, we.md, qb.md, zo.md, se.md.
