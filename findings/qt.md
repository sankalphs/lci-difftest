# QT: GitHub size and count limits at the edge (lci main 138b83f2, Windows + WSL vs GitHub)

lci: Windows `lci` and WSL `~/.local/bin/lci` = `0.0.0-dev+138b83f2`. Both hosts gave the same result in every case run on both (the `é`/`a` dispatch inputs ran on Windows only).
The limit code that the findings name has no change between 138b83f2 and e363bbc7 (`git diff 138b83f2 e363bbc7` on
`internal/expr/template.go`, `internal/act/exprparser`, `internal/workflow/load.go`, `internal/runner/concurrency.go`,
`internal/planner/inputs.go`). Regressions were checked with a 5b2d0a9 build (Windows).
GitHub run URLs: https://github.com/sankalphs/lci-difftest/actions/runs/<id>.

## 1. Expression length is checked per `${{ }}` part; GitHub checks the whole value as one `format()` expression, so a `run:` script over 21000 chars with one `${{ }}` runs

- OS: both. Severity: medium (false green; any `run:` script over about 21,000 characters that holds one `${{ }}`).
- GitHub turns a value with text and `${{ }}` into one expression `format('<text with {0}>', <expr>, ...)`, and a bare
  `if:` without a status function into `success() && (<expr>)` (15 more characters). It checks the 21,000-character
  limit (and the depth limit) on that whole expression, at load: `Invalid workflow file: ... (Line: 8, Col: 14):
  Exceeded max expression length 21000`. lci (`limits()` in `internal/expr/template.go:460`, called per part from
  `sources()`/`LiteralAccess()` at `:407`/`:431`) checks each `${{ }}` part alone, and a bare `if:` without the wrapper.
- Minimal fixture: `qt-min-exprwrap`.
  ```yaml
  # rt.yml: 22,000 characters of script text and one short expression
  on: push
  jobs:
    t:
      runs-on: ubuntu-latest
      steps:
        - run: |
            # yyyy... (22000 x y)
            echo "DIFF::rt=${{ github.event_name }}"
  # ifw.yml: a bare if: of 20,986 characters (with the wrapper 21,001)
        - if: "!startsWith('xxx...', 'Q')"
          run: echo "DIFF::ifw=ran"
  ```
- Expected (GitHub): `rt.yml` run 49478586458 and `ifw.yml` run 49478584958: `Exceeded max expression length 21000`,
  no jobs. Control `ctrl.yml` run 49478588148 passes.
- Actual (lci, Windows and WSL): both files load and pass (`rt=push`, `ifw=ran`); `lci run --json` is ok.
- Repro: `lci run --json --no-cache --os-policy all --parallel 1` in a clone of branch `fx/qt-min-exprwrap`.
- More GitHub data (fixtures `qt-load1`, `qt-load2`; lci passes each one that GitHub refuses):

  | case | GitHub | lci |
  |---|---|---|
  | `run:` with 20,000 chars of text + `${{ github.event_name }}` | runs (49477253057) | runs |
  | the same with 22,000 / 30,000 chars of text | refused (49477251026, 49477246279) | runs |
  | 22,000 chars of text, no expression | runs (49477252975) | runs |
  | `echo "DIFF::k=${{ <expr of exactly 21000> }}"` | refused (49454619045) | runs |
  | two `${{ }}` of 11,000 chars in one `run:` | refused (49477248079) | runs |
  | `env:` value `"a ${{ <20990> }}"` | refused (49477236022) | runs |
  | whole value `${{ <21000> }}` (no text) | runs (49477253138) | runs |
  | step `if:` bare 20,985 / 20,986 chars | runs (49477252940) / refused (49477239493) | runs / runs |
  | step `if:` with a status function, 21,000 chars (`always() && ...`) | runs (49477252914) | runs |
  | job `if:` bare 20,990 chars | refused (49477244792) | runs |
  | 49 nested parentheses inside `echo "...${{ }}"` (`format(` adds a level) | refused, depth error (49454627960) | runs |
- Not measured: whether GitHub doubles `'` and `{`/`}` of the text in the `format()` string before it counts.
- Duplicates: #134 (closed; its fix added `limits()` per part). No open issue.

## 2. Expression depth: GitHub also counts nested `[ ]` indexes, `!` and `.a.a` property chains toward 50 (at load and at run time); lci counts only parentheses

- OS: both. Severity: low (false green).
- GitHub refuses at load (`Exceeded max expression depth 50: '<token>'. Located at position <n> ...`):
  - 50 nested indexes `github[github[...github['sha']...]]`: run 49478598142 (`''sha''`, position 351);
  - 50 `!` before `false`: run 49478596474 (`'false'`, position 51);
  - `github.a.a...` with 50 `.a`: run 49478594681 (`'a'`, position 106);
  - 30 parentheses around 30 nested indexes: run 49454612211 (`qt-load1` `dm60`).
- GitHub fails at run time (the file loads), consistent with a depth check on the evaluated tree: `${{ <49 nested indexes> == null }}` in `env:` gives
  `##[error]The template is not valid. ... Exceeded max expression depth 50`, job failure (run 49478599820).
- lci (`limits()`, `internal/expr/template.go:460`) counts only `(` tokens: all five files pass on Windows and WSL
  (`idx50=`, `not50=false`, `dot50=`, `idx49eq=true`).
- Minimal fixture: `qt-min-exprdepth` (files `idx50.yml`, `not50.yml`, `dot50.yml`, `idx49eq.yml`, `ctrl.yml`).
  ```yaml
      steps:
        - env:
            X: ${{ !!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!false }}   # 50 x !
          run: echo "DIFF::not50=$X"
  ```
- Repro: `lci run --json --no-cache --os-policy all --parallel 1` in a clone of `fx/qt-min-exprdepth`.
- Matching: 49 `!`, 49 parentheses (whole value) and 61 operands joined by `&&` run on both (49477252890,
  49477252851, 49477252902).
- Duplicates: #134 (closed). No open issue.

## 3. (low) A YAML value nested exactly 50 levels (lci's count) runs in lci; GitHub refuses the file ("Maximum object depth exceeded")

- OS: both. Severity: low (false green at one depth).
- ADR 0135 says "more than 50 levels" is refused, with the root mapping as level 1 (`maxYAMLDepth = 50`,
  `internal/workflow/load.go:437`, `tooDeep` at `:465`). GitHub refuses 50 in that count: a matrix value of 45 nested
  flow sequences (`jobs` 2, job 3, `strategy` 4, `matrix` 5, value 6..50) and a sequence with 44 nested mappings.
- Minimal fixture: `qt-min-yamldepth2`.
  ```yaml
  jobs:
    t:
      runs-on: ubuntu-latest
      strategy:
        matrix:
          v: [[[[ ... 45 x [ ... 1 ... ]]]]
      steps:
        - run: echo "DIFF::yd50b=ran"
  ```
- Expected (GitHub): `yd50b.yml` run 49479694974 and `ydm50b.yml` run 49479696760: `Invalid workflow file ...
  Maximum object depth exceeded`. Depth 51 and more are refused on both sides (`qt-load1`).
- Actual (lci, Windows and WSL): both files load; the jobs pass (`yd50b=ran`, `ydm50b=ran`).
- Repro: `lci run --json --no-cache --os-policy all --parallel 1` in a clone of `fx/qt-min-yamldepth2`.
- Note: at depths 46-49 GitHub loads the file but the matrix job gets a runner and hangs with no steps until cancelled
  (runs 49477252938, 49477252876, 49477253142, 49477252821, 49454657074). That is a GitHub fault; lci runs those jobs.
- Duplicates: #134 (closed; the YAML depth part came from a comment there). No open issue.

## 4. Expression memory: `a == b` of two 3 MiB step outputs fails on GitHub (over 10 MB in all); lci checks each value alone and passes

- OS: both. Severity: low (false green).
- GitHub fails the step: `##[error]The template is not valid. .github/workflows/mem.yml (Line: 17, Col: 14): The
  maximum allowed memory size was exceeded while evaluating the following expression: format('echo "{0}"',
  (steps.p.outputs.a == steps.p.outputs.b ...`, and warns `Encountered an error when evaluating display name ...`.
  Each value alone is 26 + 2 x 3 MiB = 6 MiB; both operands together are 12 MiB, over the 10 MB of ADR 0135. The
  result is consistent with GitHub adding up the values side by side in one expression (one failing case measured).
- lci (`evaluateNode`, `internal/act/exprparser/interpreter.go:143`) tests each value against `MaxMemory` alone, so
  the step passes.
- Minimal fixture: `qt-min-exprmem`.
  ```yaml
      steps:
        - id: p
          shell: python
          run: |
            import os
            f = open(os.environ['GITHUB_OUTPUT'], 'a')
            f.write('a=A' + 'b' * (3 * 1024 * 1024 - 2) + 'Z\n')
            f.write('b=A' + 'c' * (3 * 1024 * 1024 - 2) + 'Z\n')
        - id: eq
          continue-on-error: true
          run: echo "${{ steps.p.outputs.a == steps.p.outputs.b }}"
        - if: always()
          run: echo "DIFF::eq=${{ steps.eq.outcome }}"
  ```
- Expected (GitHub): run 49478618109: `eq=failure`. Actual (lci, Windows and WSL): `eq=success`.
- Same in `qt-run1` `mem.yml` (run 49478162922): `mem=failure,success,success,success,success` on GitHub, all
  `success` in lci. Matching there: `c == c` with 2 MiB (8 MiB in all), `contains(a, 'Z')`, `startsWith(a,'A') &&
  startsWith(b,'A')` (the `&&` operands are not side by side), `format('{0}{1}', c, c) == ''` (4 Mi chars).
- Repro: `lci run --json --no-cache --os-policy all --parallel 1` in a clone of `fx/qt-min-exprmem`.
- Duplicates: #134 (closed; the per-value check came from its 5 MiB comment). No open issue.

## 5. (main only) (low) A concurrency group of exactly 400 characters from an expression fails the job in lci; GitHub runs it (GitHub refuses more than 400 UTF-8 bytes)

- OS: both. Severity: low (false red). 5b2d0a9 runs the job, as GitHub does.
- GitHub's limit is the UTF-8 byte length of the group, over 400 refused (same rule for a literal group at load and an
  expression group at run time):

  | group (from `${{ format('{0}', '...') }}`) | chars | UTF-8 bytes | GitHub | lci main |
  |---|---|---|---|---|
  | 399 x `a` | 399 | 399 | runs (49479708279) | runs |
  | 400 x `a` | 400 | 400 | runs (49480402839, 49479708367) | **fails** `setup` |
  | 401 x `a` | 401 | 401 | fails (49480402858) | fails |
  | 200 x `é` | 200 | 400 | runs (49478577475) | runs |
  | 133 x `中` | 133 | 399 | runs (49479708386) | runs |

- lci (`internal/runner/concurrency.go:122`): `utf8.RuneCountInString(group) >= maxGroupLen` (400). The `>=` fails
  400; GitHub's text "must be less than 400 characters" does not match what it does.
- Minimal fixture: `qt-min-cgroup` (file `x400.yml`).
  ```yaml
  jobs:
    t:
      runs-on: ubuntu-latest
      concurrency:
        group: ${{ format('{0}', 'aaaa... (400 x a)') }}
      steps:
        - run: echo "DIFF::x400=ran"
  ```
- Actual (lci main, Windows and WSL): job failure, `concurrency: the group has 400 characters; GitHub fails it:
  Concurrency group name must be less than 400 characters`. lci 5b2d0a9: `x400=ran`.
- Repro: `lci run --json --no-cache --os-policy all --parallel 1` in a clone of `fx/qt-min-cgroup`.
- Duplicates: #291 (closed; its report measured 548 and 593 characters, and a literal 400). No open issue.

## 6. (main only) (low) Dispatch inputs: lci counts UTF-16 code units toward the 65535 limit and refuses 33,000 emoji; GitHub counts code points and runs them

- OS: both. Severity: low (false red; `lci run --inputs` refuses, exit 2). 5b2d0a9 runs the dispatch, as GitHub does.
- GitHub dispatch API (`gh workflow run disp.yml --ref fx/qt-min-dispsize --json < in.json`):

  | input `s` | code points | UTF-16 units | UTF-8 bytes | GitHub | lci main |
  |---|---|---|---|---|---|
  | 40,000 x `é` | 40,000 | 40,000 | 80,000 | runs (49479723407) | runs |
  | 33,000 x U+1F600 | 33,000 | 66,000 | 132,000 | runs (49480423352, `disp=true`) | refused |
  | 65,000 x U+1F600 | 65,000 | 130,000 | 260,000 | runs (49479847872) | refused |
  | 65,600 x U+1F600 or x `é` | 65,600 | | | HTTP 422 `inputs are too large.` | refused |

  (49479847872 and 49479818115 on `fx/qt-misc` failed later in the step only: their `env:` value of 132-260 KB is over
  the Linux exec limit for one string; the run started.)
- lci (`inputsSize`, `internal/planner/inputs.go:79`) counts UTF-16 units: `usage.flag_value`, `.github/workflows/
  disp.yml: inputs are too large. The given values have 66000 characters; GitHub refuses 65535 or more`.
- Minimal fixture: `qt-min-dispsize`.
  ```yaml
  on:
    push:
    workflow_dispatch:
      inputs:
        s:
          type: string
          default: ""
  jobs:
    t:
      if: github.event_name == 'workflow_dispatch'
      runs-on: ubuntu-latest
      steps:
        - run: echo "DIFF::disp=${{ startsWith(inputs.s, '😀') }}"
  ```
- Repro: `python -c "import json;json.dump({'s':'\U0001F600'*33000}, open('in.json','w',encoding='utf-8'))"`;
  `lci run --json --no-cache --os-policy all --parallel 1 --event workflow_dispatch --workflow disp.yml --inputs @in.json`
  in a clone of `fx/qt-min-dispsize` (main: exit 2; 5b2d0a9: ok, `disp=true`).
- Duplicates: none open (the limit came from #134; ADR 0135 says the unit was not measured).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| qt-load1 (38 load-limit files) | file size, non-ASCII expression length, YAML depth 51+, depth 50 parens: MATCH; expression wrapper, `[`/`!` depth, YAML depth 50: differ (see the expression length, depth and YAML depth findings) | same |
| qt-load2 (28 files) | as qt-load1; depth 46-49 matrix jobs hang on GitHub (cancelled) | same |
| qt-run1 (annotations, summary, memory, 1000-job chain, 300 call inputs) | MATCH except `mem` | same |
| qt-misc (groups, environment, dispatch) | group of 200/199 emoji differ; dispatch differ | same |
| qt-cg (group length bisection) | 400 x `a` and 101-399 non-ASCII chars over 400 bytes differ | same |
| qt-min-exprwrap | differs (GitHub refuses, lci passes) | same |
| qt-min-exprdepth | differs | same |
| qt-min-yamldepth (no GitHub run: same file blob as qt-load1 `yd50.yml`) | - | - |
| qt-min-yamldepth2 | differs | same |
| qt-min-exprmem | differs | same |
| qt-min-cgroup | differs | same |
| qt-min-dispsize (dispatch) | differs | same |

All local runs: `lci run --json --no-cache --os-policy all --parallel 1` in a fresh clone of the branch (Windows) or in
WSL `~/qt-scratch` (driver `findings/qt_tool.py`, generator `findings/qt_gen.py`).

## Comment candidates

- **#291** (checked on main 138b83f2): GitHub's concurrency group limit is more than 400 UTF-8 bytes, also for a literal
  group, which GitHub refuses at load (`Invalid workflow file: .github/workflows/l401.yml#L1 (Line: 8, Col: 7):
  Concurrency group name must be less than 400 characters`). lci main checks only groups from an expression and counts
  characters, so these run green in lci and fail on GitHub: a literal group of 401 x `a` (run 49480399367) or 201 x `é`
  (run 49480400656); an expression group of 101 x U+1F600 (404 bytes, run 49480402909), 201 x `é` (run 49480402825),
  134 x `中` (402 bytes, run 49479708429). Fixture `qt-min-cgroup` (`l401.yml`, `le201.yml`, `xm101.yml`, `xe201.yml`)
  on branch `fx/qt-min-cgroup` of sankalphs/lci-difftest; `lci run --json --no-cache --os-policy all --parallel 1`.
  Code: `internal/runner/concurrency.go:122` (`expr.Contains(raw) && utf8.RuneCountInString(group) >= 400`).

## Notes

- The expression length, expression depth, YAML depth and expression memory findings are all in the area of closed
  #134 (main's fix for it does not cover these forms); 5b2d0a9 has no such checks, so they are not regressions. They
  can be new issues (as #793 was) or comments on #134.
- The group finding at exactly 400 and the dispatch-size finding are main-only (5b2d0a9 built from source and run on
  Windows: `x400=ran`, dispatch ok `disp=true`). The rest of the group differences (non-ASCII, literal) also occur on
  5b2d0a9, so they went to the #291 comment candidate.
- Environment name of 128 x U+1F600 (`qt-misc` `envm128.yml`, run 49478577501): GitHub ran the job green but added a
  failure annotation `Unable to create environment with name "..."`, and the environment existed afterward (I deleted
  it). lci runs green with no annotation (it counts 128 characters, under 255). Odd GitHub result, not reported.
- GitHub page parsing: the load error of two runs (`dn51`, `ele14k`) did not show in the HTML; they had no jobs (refused).
- lci-side output of every local run (sizes and markers only): `findings/out_qt_1.log`.
- Not compared: blanks inside `${{ }}` (`qt-load1` `elw`): the `format()` wrapper alone made that value too long.
- Memory: free commit memory was 19-24 GB before each lci run.

## Checked and matching

| case | fixture / file | result |
|---|---|---|
| workflow file of 500,000 / 512,000 bytes runs; 512,001 / 516,000 / 520,000 / 524,288 / 524,289 / 528,000 refused | qt-load1 `fs*` | MATCH (GitHub: "Workflow file exceeds the maximum allowed size of 500 KB.") |
| file of 600,000 bytes of `é` (~300k chars) and 700,002 bytes of `中` | qt-load1 `fsu600k`, `fsc700k` | both refused: GitHub counts bytes, as lci |
| expression of 15,019 `é` (30,019 bytes) in `run:` and in a bare `if:` | qt-load1 `elu15k`, `ifu15k` | both refused (`Exceeded max expression length 21000`): GitHub counts UTF-8 bytes here, as lci |
| expression of 7,000 emoji (`ele14k`) | qt-load1 | both refused (GitHub error text not read) |
| the 15,019-`é` expression inside a local composite `action.yml` | qt-load1 `acu15k` | both run (`false`) |
| expression length 21,001 ASCII; YAML depth 51/52/55 | qt-load1 | both refused |
| 50 nested parentheses (whole value) | qt-load2 `wp50` | both refused |
| annotations: 12 errors + 12 warnings + 12 notices + exit 1 in one step; 6 steps x 10 warnings; 3 errors in another job | qt-run1 `ann.yml` | MATCH with the check-run annotations API: 10 per level per step (exit-code error dropped), 50 per job, the third job keeps its 3 |
| step summary of 1,048,577 bytes and of 2 MiB | qt-run1 `sum.yml` | MATCH: step success + error annotation `$GITHUB_STEP_SUMMARY upload aborted, supports content up to a size of 1024k, got 1024k/2048k` |
| `needs` chain of 1000 jobs, root `if: false`, plus an `always()` job | qt-run1 `chain.yml` | MATCH: GitHub 1001 jobs, `chain=skipped` |
| reusable call with 300 declared inputs, each given 400 chars (120 KB) | qt-run1 `rin.yml` | MATCH `rin=400,400` |
| dispatch 33,000 / 40,000 x `é` and 65,000 x `a` run; 65,600 x `é` refused (GitHub 422, lci `usage.flag_value`) | qt-misc / qt-min-dispsize `disp.yml` (lci on Windows) | MATCH |
| concurrency group 399 x `a`, 200 x `é`, 100 x emoji (400 bytes), 133 x `中` | qt-cg, qt-misc | both run |

## Ruled out

- Matrix over 256 legs through `include` or a run-time `fromJSON` matrix: `internal/planner/matrix.go:223` counts the
  legs after include and exclude, in the same function for both; #135 covers the rest. Not run.
- Covered before (UY, YK, YU, V): env block sizes, GITHUB_ENV/GITHUB_OUTPUT sizes, 40 KB scripts, 513 jobs, 1200 job
  outputs, job output size (#137, #615), call outputs (#742 open), artifact names (#806 open), cache keys.
- Not tested: `maxTemplateChars` edge between 1,000,000 and 2,000,000 (GitHub is very slow there); 50 MB of outputs per
  run; a step summary of exactly 1 MiB (it hangs the GitHub job, YK); job display names over 100 chars (display only).
