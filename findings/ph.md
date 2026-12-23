# PH: problem matchers, annotations and stdout commands, lci main e0abca6

Linux only (Ubuntu 24.04 host). Area: the matcher engine and command parser of batches 10-12 (ADR 0176, ADR 0188, #704-#709, #798, #799).
Expected values are measured on GitHub. The source of actions/runner (`OutputManager.cs`, `IssueMatcher.cs`) is cited from memory and was used to choose cases.
Tools: `findings/ph_ann.py` (compares annotations), `findings/ph_gen.py` (writes ph-regex: one matcher for each regex or JSON form).
lci 5b2d0a9 has no matcher engine. It was run on ph-min-streams, ph-min-badmatch, ph-min-utf16match, ph-min-matchrepo, ph-min-matchtag and ph-min-gov1: all jobs `success`, no matcher annotations.

## 1. Multi-line problem matchers: GitHub keeps the state of stdout and stderr apart; lci shares it, so a traceback on stderr is lost when a stdout line comes between, and two streams can join into one annotation

- Key ph1. Fixture `ph-min-streams`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has no matcher engine (#96), so this is not a regression.
- Duplicate check: no issue has matcher state per stream. #308 (closed) is about lines, #705 (closed) about unrelated lines on one stream.

A multi-line matcher on a step that writes to both streams. Minimal workflow (fixture `ph-min-streams`; `trace` is the matcher of setup-python: `File "...", line N, in ...` and then `raise X('...')`; `list` is a `loop: true` matcher in the form of eslint-stylish):

```yaml
- run: echo "::add-matcher::.github/m/m.json"
- run: |
    echo '  File "src/calc.py", line 2, in sub' >&2
    sleep 0.5
    echo "progress 50%"
    sleep 0.5
    echo "    raise ValueError('s1 traceback on stderr')" >&2
- run: |
    echo "== src/x.c"
    sleep 0.5
    echo "  1 s2 joined from two streams" >&2
- run: |
    echo "== src/x.c"
    echo "  1 s3 first"
    sleep 0.5
    echo "NOTE s4 on stderr" >&2     # a one-line matcher
    sleep 0.5
    echo "  2 s5 second"
```

| case | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51248113361) | lci |
|---|---|---|
| traceback on stderr, a stdout line between its lines | error `s1 traceback on stderr` at src/calc.py:2 | none |
| first line on stdout, second line on stderr | none | warning `s2 joined from two streams` at src/x.c:1 |
| loop on stdout, a match on stderr between | `s3`, `s4`, `s5 second` at src/x.c:2 | `s3`, `s4` only |

**Likely cause:** the runner makes one `OutputManager` for stdout and one for stderr, each with its own `IssueMatcher` objects. In lci both streams feed one `stepOutput`: `internal/runner/output.go:flush` calls `matchLine`, and `internal/runner/matcher.go:matchLine`/`stepMatchers` use the one list `o.mruns`. The match state (and the reset of the other matchers) must be per stream.

Effect: any tool that logs to stdout while a compiler or interpreter writes to stderr. lci's `result.annotations` misses the file and line of the error.

The values below are annotations. Compare them with `DIFFTEST_WORK=<dir> python3 findings/ph_ann.py ph-min-streams` (in sankalphs/lci-difftest; it reads the check-run annotations and lci's `result.json`).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-streams   # pushes fx/ph-min-streams, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-streams https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-streams
lci run --json --os-policy strict --no-cache
```

## 2. `::add-matcher::` accepts matcher files that GitHub refuses: a property set twice, a group number out of range, `loop` without `message`, an unknown default `severity`, a duplicate owner, a non-integer index (false green)

- Key ph2. Fixture `ph-min-badmatch`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 passes too (it does not read the file, #356), so this is not a regression.
- Duplicate check: #356 (closed) asked for the checks of a missing or invalid file; its fix covers bad JSON, no owner, no pattern, `loop` on the wrong pattern and no `message`. va.md had four of these cases as a comment candidate for #356; they still pass on e0abca6. Duplicate owner and wrong types are new.

GitHub fails the step (`Unable to process command '::add-matcher::...' successfully.`); in lci it passes. Minimal workflow (fixture `ph-min-badmatch`, one step for each file):

```yaml
- id: twice
  continue-on-error: true
  run: echo "::add-matcher::.github/m/twice.json"
```

| matcher (shortened) | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51248072423) | lci |
|---|---|---|
| two patterns set `"message":1` | failure: `The property 'message' is set twice` | success |
| `"regexp":"^X (.*)$","message":1,"line":2` | failure: `The property 'line' is set to 2 which is out of range` | success |
| last pattern `"line":1,"loop":true` without `message` | failure: `The loop pattern must set 'message'` | success |
| `"severity":"info"` on the matcher | failure: `Matcher 'severity' contains unexpected default severity 'info'` | success |
| two matchers with `"owner":"dup"` | failure: `Duplicate owner name 'dup'` | success |
| `"line":"one"` | failure: `Could not convert string to integer: one. Path 'problemMatcher[0].pattern[0].line', ...` | success |

More forms of the same checks (fixtures `ph-regex` job `js`, https://github.com/sankalphs/lci-difftest/actions/runs/51244624774, and `ph-enc`, https://github.com/sankalphs/lci-difftest/actions/runs/51247242933). Failure on GitHub and success in lci: an index of `-1`, `1.0`, `1.5`, `1e0`, `3000000000`, `"0x1"` or `undefined`; `"message":true`; `"loop":null` and `"loop":"yes"`; `"severity":" error"`; `"owner":{"a":1}`; the same property twice when it is not `message`. `"loop":1` is `true` on GitHub (lci: false, so only the first line of the loop gives an annotation), and `"regexp":5` is the pattern `5` (lci: an empty pattern).

**Likely cause:** `internal/runner/matcher.go:checkMatcher` checks only the owner, that there are patterns, the place of `loop`, brackets, and that some pattern has a `message`. `jsonIndex`, `isTrue` and `jsonText` turn a value of another type into "not set". The runner's `IssueMatchersConfig.Validate`/`IssuePatternConfig.Validate` also check the owners, the default severity and each index against the number of groups. `::remove-matcher::<file>` must stay without these checks (it only reads the file).

ADR 0033 lists the checks that lci makes; these are not in the list and are not named as a gap.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-badmatch   # pushes fx/ph-min-badmatch, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-badmatch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-badmatch
lci run --json --os-policy strict --no-cache
```

## 3. (low) Problem matcher patterns with .NET syntax such as `\e`, `\Z`, `(?x)`, `(?>...)`, `(?#...)`, `{1,2000}` or a repeated group name never match, with no message; patterns that .NET refuses (`(?P<n>...)`, `a++`, `[z-a]`) pass

- Key ph3. Fixture `ph-min-netregex`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). Part 1 and 2 are not regressions (no matcher engine in 5b2d0a9). Part 3 is new on main.
- Duplicate check: #709 (closed) covers patterns that compile in both engines; #356 (closed) the bracket errors. None for these forms.

**1. Valid on GitHub, never a match in lci.** Fixture `ph-min-netregex`: each step adds one matcher and prints one line that it matches.

| pattern | line | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51248101469) | lci |
|---|---|---|---|
| `^\e\[31m(n1 .*?)\e\[0m$` | a red `n1 escape` | notice | none |
| `^(n2 .*)\Z` | `n2 end anchor` | notice | none |
| `(?x) ^ ( n3 \s .* ) $  # free spacing` | `n3 free spacing` | notice | none |
| `^(n4 (?>\w+) .*)$` | `n4 atomic group` | notice | none |
| `^(?:n5e (?<m>.*)\|n5w (?<m>.*))$` | `n5w n5 same name twice` | notice | none |
| `^(n6 .{1,2000})$` | `n6 repeat count over 1000` | notice | none |
| `^(n7(?# the text) .*)$` | `n7 comment` | notice | none |
| `^(n8 \p{IsBasicLatin}+)$` | `n8 unicode block` | notice | none |
| `(?n)^n9 (a\|b) (?<m>.*)$` | `n9 a n9 explicit capture` | notice | none |

Also in `ph-regex` (https://github.com/sankalphs/lci-difftest/actions/runs/51244624774): `\G`, balancing groups, `\q` (a plain `q` with the ECMAScript option), `[\b]`, `\cA`, `(?:x{1,500}y){1,3}`, `\p{IsCyrillic}` match on GitHub only. `[^\S]` and `[\S]` treat `\v` in another way (the `\s` rule of #709 is not applied to `\S` in a class). `\Qa.b\E` and `\101` match in lci only.

**2. Refused by GitHub, accepted by lci (false green).** Fixture `ph-min-badmatch` (https://github.com/sankalphs/lci-difftest/actions/runs/51248072423), step `failure` on GitHub, `success` in lci: `(?P<msg>.*)` (Python form: `Unrecognized grouping construct`; in lci the matcher even works), `\w++` (`Nested quantifier '+'`), `[z-a]` (`[x-y] range in reverse order`). `ph-regex` job `inv` has 17 more, such as `*a`, `a**`, `a{3,1}`, `\p{Greek}`, `\pL`, `\x{41}`, `(?U)`, `[a-\d]`, `(?<1a>x)`.

**3. (main only) Accepted by GitHub, refused by lci (false red).** `^X ([[:alpha:]+)$` (`[` is a character in a .NET class, so `[[:alpha:]` is a whole class): GitHub `success`; lci fails the step with `Invalid pattern '^X ([[:alpha:]+)$': missing closing ]`. lci 5b2d0a9 passes.

**Design note:** ADR 0137 and ADR 0176 name lookaround and backreferences as patterns that never match, and ADR 0033 says that other Go/.NET syntax differences are not checked. So part 1 and 2 are a documented limit in general; the list shows which common forms fall under it. Most of them have a Go form (`\e` = `\x1b`, `\Z` = `$`, a comment is nothing, `(?x)` = the pattern without blanks, `(?n)` = non-capturing groups, `{1,2000}` = `{1,1000}` + `{0,1000}`). For the rest a `##[warning]` or a gap such as "problem matcher '<owner>' cannot run in lci" would tell the user why the annotations are missing; now there is no sign of it.

**Likely cause:** `internal/runner/matcher_regex.go:compileMatcherPattern` drops the compile error (`re` is nil); `internal/runner/matcher.go:checkPattern` reports only bracket errors, and it compiles the raw .NET pattern with Go rules instead of the text that `dotnetPattern` gives (part 3).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-netregex   # pushes fx/ph-min-netregex, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-netregex https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-netregex
lci run --json --os-policy strict --no-cache
```

## 4. (main only) `::add-matcher::` fails for a matcher file in UTF-16 or UTF-32 with a BOM; GitHub reads it

- Key ph4. Fixture `ph-min-utf16match`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 passes these steps, so the failure is new on main.
- Duplicate check: #704 (closed) fixed the UTF-8 BOM, comments and commas; none for UTF-16.

Windows PowerShell 5.1 writes UTF-16 LE with `>` and `Out-File`. Minimal workflow (fixture `ph-min-utf16match`: the same matcher JSON as UTF-8 with BOM, UTF-16 LE and UTF-16 BE):

```yaml
- uses: actions/checkout@v5
- id: le
  continue-on-error: true
  run: |
    echo "::add-matcher::.github/m/le.json"
    echo "le matcher works"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51248118726):** `u8`, `le` and `be` are `success`, each with its notice (`le matcher works`, ...). UTF-32 LE works too (`ph-enc` step `e_u32le`, https://github.com/sankalphs/lci-difftest/actions/runs/51247242933). UTF-16 without a BOM fails on both sides.

**Actual (lci):** `u8` passes. `le` and `be` fail (false red):

```
##[error]Unable to process command '::add-matcher::.github/m/le.json' successfully.
##[error]Unexpected character encountered while parsing value: �. Position 0.
```

**Likely cause:** `internal/runner/matcher.go:parseMatcherFile` removes only a UTF-8 BOM. The runner's `File.ReadAllText` finds the encoding from the BOM (UTF-8, UTF-16 LE/BE, UTF-32). lci has such a decoder for step output (#309) and env files (#122).

Two more forms that GitHub accepts and lci refuses (`ph-enc`, rare): an unknown property with the value `NaN` or `new Date(1)`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-utf16match   # pushes fx/ph-min-utf16match, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-utf16match https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-utf16match
lci run --json --os-policy strict --no-cache
```

## 5. setup-dotnet, setup-node and setup-rust-toolchain shims add the newest problem matchers at every tag: setup-dotnet before v5.4.0 gives no column and no annotation for an indented line; setup-node v1 to v4.1 other eslint matchers

- Key ph5. Fixture `ph-min-matchtag`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 makes no matcher annotation at all, so the extra annotations are new on main and the wrong columns are not a regression.
- Duplicate check: #770 and #842 (closed) are setup-java v6 and setup-uv. None for other tags of setup-dotnet, setup-node or setup-rust-toolchain.

The matcher files changed between tags of these actions; the shims have one copy. Minimal workflow (fixture `ph-min-matchtag`):

```yaml
- uses: actions/checkout@v5
- uses: actions/setup-dotnet@v4      # second job: @v6
  with: {dotnet-version: '8.0.x'}
- run: cat cs.txt
# cs.txt:
# src/App.cs(5,13): error CS0103: c1 name does not exist [app.csproj]
#   src/App.cs(6,2): warning CS0168: c2 indented [app.csproj]
```

| job | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51248095583) | lci |
|---|---|---|
| setup-dotnet@v4, `c1` | error at src/App.cs:5, no column | error at src/App.cs:5, column 13 |
| setup-dotnet@v4, `c2` (indented) | none | warning at src/App.cs:6, column 2 |
| setup-node@v3, `src/a.js: line 5, col 7, error - ...` (lower case) | none | error at src/a.js:5 |
| setup-node@v3, stylish block with an indented file name | none | error at src/a.js:1 |
| setup-node@v3, stylish lines without a file line | none | error (second line) |
| setup-dotnet@v6, setup-node@v6 | the same as lci | |

- A real `dotnet build` of a project with a compile error and three warnings (`ph-real2` job `cs4`, https://github.com/sankalphs/lci-difftest/actions/runs/51249125788): 16 of 16 annotations have a column in lci and none on GitHub. With setup-dotnet@v6 all 8 match.
- `csc.json` changed in setup-dotnet v5.4.0 (checked v4.3.1 to v6). The older pattern also refuses `(l,c,l,c)`, `1>` before the path and a code without digits (`ph-setup`, https://github.com/sankalphs/lci-difftest/actions/runs/51244629936: jobs dotnet-v2, dotnet-v4, dotnet-v5_3_0).
- `eslint-stylish.json` and `eslint-compact.json` changed after setup-node v4.1.0 and before or in v4.4.0 (`ph-setup` jobs node-v3, node-v4_1_0, node-v4). `tsc.json` of v1 has no line and column and does not read `file.ts:3:4 - error` (job node-v1).
- setup-rust-toolchain: before v1.11.0 `rustfmt` reads only `Diff in <file> at line N:`. With v1.10.0 the line `Diff in <file>:2:` gives nothing on GitHub and a warning in lci (`ph-min-matchrust`, https://github.com/sankalphs/lci-difftest/actions/runs/51248855318).
- setup-python, setup-uv, setup-java and setup-go v2 to v7 have the same matchers as lci.

**Likely cause:** `internal/runner/matcher.go:shimMatchers` picks files by shim name; only setup-java looks at the ref (`javaV4Matchers`). The shims already have a tag table (`inputSince`, ADR 0159).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-matchtag   # pushes fx/ph-min-matchtag, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-matchtag https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-matchtag
lci run --json --os-policy strict --no-cache
```

## 6. (low) Problem matcher annotation keeps its file when the workspace is no checkout of the repository: GitHub drops the file in a job without checkout and after `git remote set-url origin https://x-access-token:...`

- Key ph6. Fixture `ph-min-matchrepo`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has no matcher engine (#96), so this is not a regression.
- Duplicate check: #357 and #826 (closed) are about paths of `::error file=`. None for the repository check.

GitHub keeps the file of a matcher annotation only when a `.git/config` at or above the file has `url = https://github.com/<owner>/<repo>`. Minimal workflow (fixture `ph-min-matchrepo`):

```yaml
jobs:
  remote:
    steps:
      - uses: actions/checkout@v5
      - run: |
          echo "::add-matcher::.github/m/f.json"
          echo "main.c:1: r1 before"
      - run: |
          git remote set-url origin "https://x-access-token:dummy@github.com/$GITHUB_REPOSITORY.git"
          echo "main.c:1: r2 after set-url"
  nocheckout:
    steps:
      - run: |
          # writes gen/a.c and gen/m.json
          echo "::add-matcher::gen/m.json"
          echo "gen/a.c:1: r3 no checkout"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51248089412):** `r1` at main.c:1; `r2` and `r3` without a file.

**Actual (lci):** `r2` at main.c:1 and `r3` at gen/a.c:1.

The other direction (`ph-file` job `repos`, https://github.com/sankalphs/lci-difftest/actions/runs/51244344880, step output `r06`): a file outside the workspace, in a directory whose `.git/config` has the URL of the repository, gets its path relative to that directory on GitHub (`s/o.c`); lci gives no file. Nested repositories in the workspace match.

**Likely cause:** `internal/runner/matcher.go:repoRelative` takes the workspace as the workflow repository without a check, and stops at the workspace. lci runs in the user's clone, whose own remote URL can have any form, so a text check of `.git/config` is not enough. It could compare with the state at the start of the run (a step changed the origin URL) and look if an `actions/checkout` step ran in the job.

`::error file=...::` commands keep the file on both sides.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-matchrepo   # pushes fx/ph-min-matchrepo, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-matchrepo https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-matchrepo
lci run --json --os-policy strict --no-cache
```

## 7. (low) A job that fails on an annotation cut inside a surrogate pair (ADR 0188): GitHub drops its outputs; lci keeps them. An annotation after the 50th of the job does not fail the job in lci (false green)

- Key ph7. Fixture `ph-min-surrjob`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 passes too, so this is not a regression.
- Duplicate check: #712 (closed), ADR 0188: neither case is named there.

Two cases that the fix of #712 left out. Minimal workflow (fixture `ph-min-surrjob`; the message is 4095 `a` and one emoji):

```yaml
jobs:
  outs:
    runs-on: ubuntu-latest
    continue-on-error: true
    outputs: {x: '${{ steps.o.outputs.x }}'}
    steps:
      - id: o
        run: echo "x=1" >> "$GITHUB_OUTPUT"
      - shell: python
        run: print('::notice::' + 'a' * 4095 + '\U0001F600')
  cap:
    runs-on: ubuntu-latest
    steps:   # two steps with 30 annotations each, then the same print
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51249937644):** `needs.outs.outputs.x` is empty (`needs.outs.result` is `success` through `continue-on-error`). Job `cap` is `failure`; its only annotation is the `System.AggregateException` error.

**Actual (lci):** `needs.outs.outputs.x` is `1`. Job `cap` is `success` with 50 annotations, so the run is green.

The same without `continue-on-error`: `needs.a.result` is `failure` on both, `needs.a.outputs.x` is empty on GitHub and `1` in lci (`ph-surr`, https://github.com/sankalphs/lci-difftest/actions/runs/51249119425). In that fixture these match: a composite step, a `continue-on-error` step, a step that also exits with 3, a matrix leg, `job.status` in the later steps. An 11th annotation of one level in one step does not fail the job on either side (`ph-enc` job `over10`).

**Likely cause:** `internal/runner/annotation.go:annotated` looks for the split pair only in the annotations that stay under `MaxJobAnnotations` (`kept[:room]`); the runner has no job limit in the step record. `encodeFailed` sets status and error of the leg and leaves its outputs.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-surrjob   # pushes fx/ph-min-surrjob, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-surrjob https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-surrjob
lci run --json --os-policy strict --no-cache
```

## 8. (low) Annotation message, title and file: GitHub cuts at 4096, 1024 and 1024 UTF-8 bytes; lci cuts message and title by UTF-16 units and never cuts the file

- Key ph8. Fixture `ph-min-cutbytes`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). Not a regression: 5b2d0a9 has the same or no cut (by #203 and #711).
- Duplicate check: #711 (title 1024) and #203 (message 4096), both closed, were measured with ASCII text only.

Minimal workflow (fixture `ph-min-cutbytes`):

```yaml
- shell: python
  run: |
    print('::notice title=' + '\u00e9' * 700 + '::t1 two-byte title')
    print('::notice title=' + '\u6f22' * 700 + '::t2 three-byte title')
    print('::notice title=' + 'a' * 1100 + '::t3 ascii title')
    print('::notice file=' + 'd/' * 700 + 'x.c,line=1::t4 long file')
    print('::notice::t5' + '\u6f22' * 5000)
```

| case | GitHub (https://github.com/sankalphs/lci-difftest/actions/runs/51248078590) | lci |
|---|---|---|
| title of 700 `é` | 512 characters (1024 bytes) | 700 |
| title of 700 `漢` | 341 characters and U+FFFD (cut at byte 1024) | 700 |
| title of 1100 `a` | 1024 | 1024 |
| file of 1403 characters | 1024 | 1403 |
| message `t5` + 5000 `漢` | `t5` + 1364 characters and two U+FFFD (cut at byte 4096) | 4096 characters |

**Likely cause:** `internal/runner/annotation.go:annotated` calls `cutUTF16` for the message and the title and does not cut `a.File`. The runner cuts the message at 4096 UTF-16 units first (that is why #712 exists); the service then cuts the bytes of all three values.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-cutbytes   # pushes fx/ph-min-cutbytes, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-cutbytes https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-cutbytes
lci run --json --os-policy strict --no-cache
```

## 9. (low) A problem matcher with a catastrophic pattern: GitHub stops it after three timeouts of the .NET regex and warns "Removing issue matcher '...'"; lci keeps matching and gives no warning

- Key ph9. Fixture `ph-min-slowmatch`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 has no matcher engine (#96), so this is not a regression.
- Duplicate check: none ("matcher timeout" has no hit). ADR 0137 and 0176 do not name it.

Minimal workflow (fixture `ph-min-slowmatch`; `slow.json` has `"regexp":"^((?:\\w+\\s?)+)$","message":1`):

```yaml
- run: echo "::add-matcher::.github/m/slow.json"
- run: |
    echo "first line"
    echo "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa!"
    echo "second line"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51248107994):** notice `first line`, then the warning `Removing issue matcher 'slow'. Matcher failed 3 times. Error: The Regex engine has timed out while trying to match a pattern to an input string. ...`. `second line` gives no annotation. The next step has the matcher again (`ph-file` job `comp`, https://github.com/sankalphs/lci-difftest/actions/runs/51244344880).

**Actual (lci):** notices `first line` and `second line`, no warning. The user does not learn that the matcher fails on GitHub.

**Likely cause:** Go's `regexp` runs in linear time, so there is no timeout (`internal/runner/matcher.go:submatch`). An exact copy is not possible. A static check for nested quantifiers with a note, or a line in ADR 0137, would be enough. For the record: the effect is only on annotations, never on the result.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-slowmatch   # pushes fx/ph-min-slowmatch, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-slowmatch https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-slowmatch
lci run --json --os-policy strict --no-cache
```

## 10. (low) `actions/setup-go@v1` always fails on GitHub now; the setup-go shim passes (false green)

- Key ph10. Fixture `ph-min-gov1`. OS: linux. lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 passes too, so this is not a regression.
- Duplicate check: #320 (closed) covers removed versions of cache and artifact actions, not setup-go. None for setup-go v1.

Minimal workflow (fixture `ph-min-gov1`):

```yaml
- uses: actions/setup-go@v1
  with: {go-version: '1.22.5'}
- run: echo "DIFF::ok=1"
```

**Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/51248083845):** the step `Run actions/setup-go@v1` is `failure`, with no output and no error text; the job fails. `@v2` passes. The same with `@v1.1.3`, with version 1.23.4 and without `go-version` (https://github.com/sankalphs/lci-difftest/actions/runs/51246543867, https://github.com/sankalphs/lci-difftest/actions/runs/51244629936): all 7 v1 steps in these fixtures failed. The v1 tags of setup-node, setup-python, setup-java and setup-dotnet pass there.

**Actual (lci):** `success`, Go is installed.

**Likely cause:** `internal/shims/setup.go` takes every tag. On GitHub the action (`runs.using: node12`) is forced to Node 24 (the job has that warning) and ends with a failure at once. Why it ends was not found. The shim could fail `v1` as the shims of removed cache and artifact versions do (#320), or warn.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all ph-min-gov1   # pushes fx/ph-min-gov1, runs lci, compares
# or by hand
git clone -q -b fx/ph-min-gov1 https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/ph-min-gov1
lci run --json --os-policy strict --no-cache
```

## Comment candidates

- `ph_c99.md`: #99, warnings of setup-java v1, v2, v3 and setup-dotnet v1, v2 are missing.
- `ph_c358.md`: #358, title and file of an annotation are still masked in lci.

## Fixtures

"Annotations" is the result of `findings/ph_ann.py`; the harness report compares only jobs, steps and markers.

| fixture | report | annotations | GitHub run |
|---|---|---|---|
| ph-regex | 37 markers differ (ph2, ph3) | differ (ph2, ph3) | 51244624774 (51244336835 did not start: my file had two step ids that differ only in case; lci refused it too) |
| ph-file | `subpath` is the known gap `unsupported:checkout-path` | comp (ph9), masks (#358), nocheckout, repos, setremote (ph6); paths MATCH (39) | 51244344880 |
| ph-setup | go-v1 (ph10) | dotnet v2, v4, v5.3.0, node v1, v3, v4.1.0 (ph5), java-v2 (#99); 9 jobs match apart from host paths | 51244629936 |
| ph-real | MATCH | ts 19, py 11, go 7 MATCH; c: gcc of another version, rs: host path in the message | 51244636725 |
| ph-real2 | MATCH | cs4 (ph5); cs6, java, js MATCH | 51249125788 |
| ph-life | broken by my own `rm` of a tracked file in the shared checkout; redone as ph-life2 | | 51245453592 |
| ph-life2 | MATCH | multi (ph1); bg, call, comp, node MATCH; echo and order differ only in host paths | 51246538679 |
| ph-v1 | go-v1, go2-v1, go-v1_1_3 (ph10) | dotnet-v1, java-v1 (#99) | 51246543867 |
| ph-enc | 9 markers differ (ph2, ph4) | title and file cut (ph8) | 51247242933 |
| ph-surr | markers a, coe, cap (ph7) | cap (ph7) | 51249119425 |
| ph-min-streams | MATCH | ph1 | 51248113361 |
| ph-min-badmatch | 10 markers | ph2, ph3 | 51248072423 |
| ph-min-netregex | MATCH | ph3 | 51248101469 |
| ph-min-utf16match | 2 markers | ph4 | 51248118726 |
| ph-min-matchtag | MATCH | ph5 | 51248095583 |
| ph-min-matchrust | MATCH | ph5 | 51248855318 |
| ph-min-matchrepo | MATCH | ph6 | 51248089412 |
| ph-min-surrjob | 2 markers, job cap | ph7 | 51249937644 |
| ph-min-cutbytes | MATCH | ph8 | 51248078590 |
| ph-min-slowmatch | MATCH | ph9 | 51248107994 |
| ph-min-gov1 | v1 | ph10 | 51248083845 |
| ph-min-setupwarn | MATCH | #99 | 51248861014 |
| ph-min-masktitle | MATCH | #358 | 51248867415 |

## Checked and matching

- File of a matcher annotation: `./`, `..`, `//`, absolute, blanks, a directory, a missing file, case, `\`, a file outside the workspace, `../<repo>/`, `file://`, a link to a file outside, a linked directory, a nested other repository, `fromPath` (relative, absolute, without a directory, with a trailing `/`). Line and column: 0, `007`, `-1`, empty, above Int32, blanks, Arabic digits, 2147483647.
- Severity: any case, `info`, `fatal`, `warn`, blanks (no annotation), blank message, the `severity` of the matcher in upper case or empty.
- Order of matchers across files, replace and remove by owner (any case) and by file, `owner=a,b`, `owner= b`, `##[remove-matcher owner=a;]x`, remove while commands are stopped, a matcher file deleted after the add, a failed add keeps the old matcher, an add on stderr.
- Scope: local node action (main, its stderr, post), a matcher added in a post step and read by the post of an earlier action, composite and nested composite with setup-python inside, reusable workflow, background step with matchers added on both sides.
- Multi-line state on one stream: a command between the lines (`::debug::`, `::group::`, `::warning::`), an empty line, an empty message, the match of another matcher, remove and add of another matcher, the next step, `\r`, `\n\r`.
- Text: BOM in the middle of the output, invalid UTF-8, NUL, U+2028, U+0085, `\f`, `\v`, a line without a newline, a line split over two writes, 9000 characters, `%0A` and `::x::` in a matched message, the limit of 10 per level shared by commands and matchers.
- Regex: `\z`, `\b`, `(?i)` in a class with the Kelvin sign, `(?i)i` with a dotted capital I, `[\w-.]`, `[^\W\d]`, `[\w-[\d_]]`, `\p{Lu}`, group 0, a group that takes no part, repeated captures, trailing blanks, tabs. `.` on an emoji is the gap that ADR 0176 names.
- Matcher JSON: raw tab and newline in a string, hex and octal numbers, `" 1 "`, `"+1"`, missing end brackets, text after the value, comments, `,,`, single quotes, a lone surrogate, property names in any case, a repeated property, `null` for pattern, matcher, owner or file, `[]`, an empty file, unknown properties.
- `::echo::on` and `off`: the log of 16 commands is the same line by line (deprecations, `::add-mask::***`, stop and resume, failures), except the `Added matchers` lines (see Notes).
- Annotation commands: file with a newline, blanks around `file` and `line`, `title=a=b=c`, two titles, `endLine`/`endColumn` rules, title with `%0A` or only a newline. A long `::debug::` or `::group::` with an emoji at the cut does not fail the job.
- Real tools: tsc 5.6.3 (plain, `--pretty`), eslint 9.15 (stylish, with color), python tracebacks and chained exceptions, pytest 8.3.4, mypy 1.13, ruff 0.8.2, `go vet`/`build`/`test`, gcc, cargo build/clippy/fmt/test, `dotnet build`, javac and a Java exception, `node --test`.

## Notes

- lci logs `Added matchers: '...'. Problem matchers scan ...` and `Removed matchers: ...`; no GitHub log of these fixtures has them (ADR 0137 says that the runner logs them; it seems to do so only in debug mode). Log text only, so no finding.
- An annotation written before `::add-mask::` of its text: GitHub shows the text, lci masks it (`ph-file` job `masks`, m01). This is on the safe side; not reported.
- setup-dotnet used a .NET 8 SDK of the tool cache. No Windows result.

## Ruled out

- gcc: GitHub's gcc gives errors where the host gcc 13 gives warnings (C23 rules): tool version.
- Host paths in messages (`Diff in <path>`, `Could not find file '<path>'`, setup-go cache warning).
- `failing exit codes GitHub=[] lci=[1]`: harness noise for steps that a refused command fails.
- GitHub shows control characters in annotations as `^A`, `^@`, `^E` (GitHub API or gh output); lci keeps them.
- `Adding repository directory ...` in ph-min-slowmatch: the matcher of the fixture reads the post output of actions/checkout, which the shim does not print (ADR 0040).

## Branches

Published: fx/ph-regex, ph-file, ph-setup, ph-real, ph-real2, ph-life, ph-life2, ph-v1, ph-enc, ph-surr and the 13 ph-min-* branches. No tags, no other branches.

## Filing (orchestrator)
- Filed: ph1, ph2, ph4-ph8, ph10, and ph11 (part 3 of ph3, main only: `[[:alpha:]+`). Comments on #99 and #358.
- ph3 parts 1 and 2 not filed: ADR 0033, 0137 and 0176 document that .NET/Go syntax differences are not checked and that a pattern Go cannot compile never matches.
- ph9 not filed: Go's regexp has no timeout; only a warning annotation differs, never a result.
