# MG: assumptions that nobody measured, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every GitHub value is measured; a run number N is https://github.com/sankalphs/lci-difftest/actions/runs/N.
Tools: `findings/mg_gen.py` (fixtures mg-a to mg-d), `findings/mg_issues.py` (writes `issues-mg.json` and `mg_c<N>.md`; the issue bodies are there).
Fixtures: probes `mg-a` to `mg-l`, library `mg-lib`, minimal `mg-min-*`.

## 1. Findings (`issues-mg.json`)

| key | text that was wrong or open | finding | min run | 5b2d0a9 |
|---|---|---|---|---|
| mg12 | ADR 0042, 0159 "a commit SHA is the newest version" | a SHA pin of an older version gets the newest rules in every shim: four false reds | 51475714844 | same |
| mg1 | ADR 0116 "a commit of a refused version still runs the shim" | a deprecated cache/artifact action pinned by SHA fails on GitHub, green in lci | 51472080217 | same |
| mg2 | ADR 0141 (rule not applied to refused versions) | the same version on a step with a false `if:`, also in a composite: no gap in lci | 51473389016, 51473389068 | same |
| mg3 | ADR 0130 "No run tested a longer token" | new `ghs_` format and `typ`/`kid`/`x5t` JWT are masked on GitHub only | 51472498245 | same |
| mg4 | ADR 0113 "no GitHub run tested it" | object from an expression in `concurrency:` works on GitHub | 51472843391, 51472843339, 51472843289 | group honoured there: main only; `queue` and string value differ too |
| mg5 | none (`TrimSpace` in the code) | blanks of an expression group count on GitHub | 51472858797, 51472858874 | same |
| mg6 | ADR 0113 "a literal group is not checked" | a literal group over 400 bytes: file refused | 51472850928 | same |
| mg7 | ADR 0168 "no GitHub run showed the text there" | `it.test.fail`, not `it/test.fail` | 51472866773 | no annotation at all |
| mg8 | comment of `calledLegName` "text cut to 100 characters" | caller name without a matrix is not cut | 51472866773 | main only |
| mg9 | comment of `actionText` "a UTF-16 file keeps its encoding" | typed values of a UTF-16 action.yml; UTF-32 fails | 51474093535 | same |
| mg10 | ADR 0161 "no run shows GitHub's result for them" | `0x1P4`, `-0x1p4`, `0x.8p1` are numbers | 51474346477 | text for all hex floats |
| mg11 | README, agents.md | three docs sentences | none | docs |

Comment candidates: `mg_c662.md` (checkout v5; #662 is closed, so it may need a new issue), `mg_c944.md`, `mg_c915.md`, `mg_c914.md`.

## 2. Table of claims

Verdict: C confirmed, W wrong, P partly. "Evidence" is what the text itself names.

| file | sentence (short) | claim | evidence | verdict | run |
|---|---|---|---|---|---|
| 0116 | a branch or a commit of a refused version still runs the shim | GitHub checks tags only | nothing | W, mg1 | 51472080217, 51471086981, 51473043573 |
| 0116, steps.go `deprecatedRef` | cache before 3.4 and 4.0-4.1, artifact v1-v3 refused | the set of versions | changelog | C (not refused: cache v3, v3.4.0, v4.2.0, `releases/v1`, upload v4.0.0, v4-beta, main) | 51471086981, 51473043573 |
| 0042, 0159, shims | a ref that is not a version tag (a commit SHA) is the newest version | shim rules for SHA pins | nothing (design; `wl.md` finding 1 has the artifact part, no issue was filed) | W, mg12 | 51475714844, 51475509144 |
| 0141 | the action of a skipped step is resolved too | holds for refused versions and local composites | #150 | C on GitHub, not in lci: mg2 | 51473389016 |
| 0130 | lci masks the first 36 characters; no run tested a longer token | token length | nothing | W for `ghs_`, mg3 | 51472498245, 51472064633, 51472490439 |
| 0130 | `v1.` with 40 hex digits, case not tested | both cases masked, 41 digits not | nothing | C | 51471077782 |
| 0130 | JWT is `eyJhbGciOi...` with three parts | JWT form | runs | W, mg3 | 51472490439 |
| 0113 | object with `group` and `cancel-in-progress`: no GitHub run | gap | nothing | W, mg4 | 51471074479, 51471074647, 51472079918, 51472079490 |
| concurrency.go | object with other keys fails | `Group`, extra key, no `group` fail | #291 | C (`queue` is a known key: W, mg4) | 51472079492, 51472079936, 51472079478, 51472079553 |
| 0113 | a literal group is not checked | over 400 bytes | nothing | W, mg6 | 51472072236, 51472079495, 51472073690, 51472079388, 51472075330, 51472079446, 51472077324 |
| 0113 | job groups keep their case | also between two workflows | #101, #525 | C (control: same case cancels) | 51471074344, 51471074406; control 51471074470, 51471074371 |
| 0113, wfconc.go | a blank group runs | a blank literal group | #524 | C; a blank expression group is a real group: mg5 | 51472079431, 51472079439, 51471074458, 51472079941 |
| 0168 | 25-character cut and unique suffixes, no run tested them | `ff.the-very-long-matrix-valu`, special characters to `_` | runner source | C | 51471074498 |
| 0168 | a leg cancelled before its start gets no annotation | none | nothing | C | 51471074498 |
| 0168 | a called job uses its own id | text of the annotation | nothing | W, mg7 | 51471074498, 51472079455 |
| matrix.go | names are cut to 100 characters | caller without a matrix | #204, #775 | P, mg8 | 51471074477, 51472079624 |
| 0178 | job cancel with a background process, not tested | same rule as a step timeout | runner source | C (lci differs: #944) | 51471074573 |
| 0175 | checkout v5 with NBSP and SHA: not known | keeps the old rule | nothing | W for v5, v5.1.0; C for v5.0.0, v5.0.1 | 51471087090 |
| 0183 | `toJSON` of U+0085 in `with:`: not measured | escaped | nothing | W (raw), #915 | 51471077727 |
| 0183 | server rules of a `workflow_call` output: not measured | runner rules | nothing | W, #914 | 51471077727 |
| 0183 | `ı` in server `startsWith`: not measured | folds of ı İ K ẞ Σ ǅ µ Ω | nothing | C | 51471077909 |
| 0183 / 0024 | empty items in fromJSON | server `[1,,2]` fails; runner gives an empty item | #81 | server C; runner see `pi_c81.md` | 51471077909, 51471078156 |
| 0188 | a title cut in a surrogate pair does not fail the job: no run | same | nothing | C (GitHub has U+FFFD as character 1024, lci stops at 1023) | 51471078178 |
| 0035 | cancel-timeout-minutes: unset, 0, -1, 0.5 are 5 minutes, 1.5 is 1 | values | #532 | C | 51471096462 |
| 0035 | job `timeout-minutes: 0`, -1, 0.4 are the default; that it is 360 is not measured | the job runs | nothing | P: a 75 s step survives 0, -1, 0.4, 0.9 and `${{ 0 }}`, `1.9` cancels it. 360 not measured | 51472837801 |
| 0025 | empty run-time matrix runs once | result success, matrix null | #60 | C | 51471074526 |
| 0084 | empty run-time matrix skips the job | skip | nothing | W (stale; the code follows 0025) | 51471074526 |
| 0165 | an action without a pre hook two composites deep; not tested | uses the inputs of its own composite | runner source | C (same order and inputs of all MAIN, PRE, POST lines) | 51472837741 |
| 0165 | a local composite in a repository composite; not tested | its posts run first | runner source | C (the order `mid2-Y, mid1-Y, loc2, loc1, out4, mid2, mid1, out1`) | 51472837741 |
| 0161 | `0X1p4`, `0x1P4`, `-0x1p4` stay strings; no run | text | nothing | W, mg10 | 51474097147, 51474097444, 51474097605, 51474097079, 51474097015, 51474097680 |
| 0161 | `action.yml` has no hex float | `0x1p4` is text | runner source | C | 51472837774 |
| 0087 | `-0x10`, `+0x10`, `0X10`, `0O10`, `-0o10`, `0b11` refused | file refused | #284 | C, one file each | 51474085077, 51474087236, 51474089129, 51474090734, 51474092732, 51474094524 |
| encoding.go | a UTF-16 action.yml keeps its encoding | yaml.v3 reads it as GitHub | nothing | W, mg9 | 51472837774, 51474093535 |
| encoding.go | bad UTF-8 in action.yml becomes U+FFFD | cp1252 file | #552 | C | 51472837774 |
| 0135 | a template value of 2,000,000 characters fails, 1,000,000 runs | bound in lci: 2,000,000 | runs | P: 1,747,000 runs, 1,747,600 fails (`with:`, joined and one expression); 10 MiB / 3 copies / 2 bytes = 1,747,626. No issue: too rare, and a minimal fixture prints over 1 MB | 51474568290, 51474568079 |
| 0147 | duplicate evaluated keys in env/with | also in action.yml with literal expressions | runs | C (refused at load; lci fails only when it reaches the inner step) | 51471077844 |
| 0181 | node20 actions run on node 24; `node22`, `node26` refused | same | runs | C | 51471077844 |
| 0181, scalar.go | tags on collections, `!foo` | file runs | runs | C | 51471078162, 51471077901, 51471078167, 51471078152, 51471077741, 51471078164, 51471077796 |
| 0119 | a missing file, a conflict, a directory, an OCI subject without a digest fail the step | runner source rules | runner source | C | 51471077775 |
| 0082, 0085 | umask 0022, context constants | values | runs | C (also oom_score_adj 500) | 51471078275 |

### Settled by other findings (not measured again)

Nested call deadlock #1217; max-parallel legs #1240; workflow and job group with one name #1219; later call waits #1216; `queue` from an expression #985; `cache-mode` expression (`ps.md`); `github.artifacts` #987;
`job.workflow_*` of a remote call (`nx_c94.md`); unquoted server `fromJSON` #916; `contains` memory #1163; setup-bun #956; key compare #924; step name blanks #1170; over 50 annotations (`ph.md`); lockfile pins #880, #883.

## 3. ADRs that contradict each other or the code (text only)

| old text | newer text or code |
|---|---|
| 0081 container paths are the host paths; node actions use the node of the image | 0087 `/__w`, `/__t`, `/github/home` |
| 0078 "Unsupported": calls in called workflows, caller with a matrix | 0086, 0093 |
| 0084 "skips the job" for an empty matrix | 0025, code: runs once |
| 0084 `runs-on` from needs is unsupported | 0105 |
| 0042 actions/cache restores nothing | 0082, 0095 |
| 0032 `GITHUB_RUN_ATTEMPT=1` | 0108 |
| 0137 colour codes are removed before the match | 0176 (0137 has a note) |
| 0034 base64 forms are not masked | 0033 (#32) |
| 0088 plain one-line `if:` | #550 |
| 0035 `steps.<id>.outcome == 'cancelled'` | #532 code |
| 0106 | two versions of one bullet in the same file |

## 4. Docs, tried literally

Work as printed: all commands of docs/getting-started.md except push, and `version`, `doctor`, `help`, `commands`, `schema`, `schema events`, `list`, `tools list`, `cache info`, `status` without a GitHub remote, `init`, `init --triggers`
(print, `--write` with a clean tree and a passed run, the dirty-tree guard, `git apply -R` as undo), `run --failed`, `run --rerun last`, `run --require-parity`, `trace`, `logs`, `watch --max-runs 1`, `hook install` and `uninstall` with a push to a local bare remote,
`run --event workflow_dispatch --inputs` (missing, bad choice, unknown name). Wrong sentences: mg11.

## 5. Observation, no issue

GitHub's mask step is quadratic on a long run of letters without `:`: a line of 100,000 `x` takes 15 s, 200,000 over a minute, 100,000 hex digits 8 s, 400,000 zeros or base64 at once (51473043582; lci under 0.2 s for all). A job that prints a
minified line of only letters of 0.9 million characters ran into the job timeout (51471078163). lci cannot show this; it may be worth a sentence in the docs.

## 6. Not verified

- 0110 (moved tags: `compare`, `commits`), needs tag pushes. 0125 for `pull_request`, 0133, 0173: need other events. 0166 .NET texts. 0042 merge order. The 360 minutes of `timeout-minutes: 0`.
- 0135 for `run:`: the GitHub job of `runv.yml` (51474567916) ended as failure without step results. Expected bound: the same.
- mg3: the patterns are inferred from results; a token form that was not tried can differ. mg1: only the listed refs.
- Timing dependent rows (mg4, mg5) were seen in the probe and in the minimal fixture, not three times each.
- Nothing was run on Windows or WSL.

## 7. Rule slips

- `mg-k` (two logs) and `mg-i` (`i02-bigval`) wrote 5 MB logs on GitHub: the runner prints the `with:` values. Limit was 1 MB.
- `dt/mg` grew to 2.1 GB before the cleanup (JDK, node, go and python downloads); the limit was 1 GB.
- For some minutes two lci runs were active at once (`mg-d` while `mg-e` to `mg-g` ran). One shell `sleep 60`.
- `mg-h` `h01` has `timeout-minutes` 0, -1 and 0.4 on purpose (360 minutes on GitHub), with a step timeout of 3 minutes.

## Filing (orchestrator)
- mg12 #1253, mg1 #1254, mg2 #1255, mg3 #1256, mg4 #1257, mg5 #1258, mg6 #1259, mg7 #1260, mg8 #1261, mg9 #1262, mg10 #1263, mg11 #1264; comments #662 (closed), #914, #915, #944. Repeated on e0abca6 and 5b2d0a9 (all minimal fixtures); the comments and mg11 on e0abca6 only. Leg name cut (mg8) is in result.json, `jobs[].name` is whole.
