# XM: differential fuzz of `on: push` filters (which workflows a push triggers)

lci version: `0.0.0-dev+5b2d0a9` (Windows and WSL Ubuntu-26.04).

Method: `findings/xm_gen.py` writes `fixtures/xm-fuzz` (142 one-job workflows, one filter each) and `fixtures/xm-many`.
`findings/xm_tool.py pub` pushes a base commit (`[skip ci]`) to `fx/<fx>-base`, then one fresh commit per measured ref
(branches with `/`, case, `é`, emoji, `+.@#`; empty commits; fast-forward pushes; annotated and plain tags with `/`, case, `é`).
`xm_tool.py gh` lists the GitHub runs of every SHA (a failed run with no jobs = refused file). `xm_tool.py win|wsl` runs
`lci plan --json` (tags: `--tag`) in a clone with the same remote refs (new branch = unpushed local branch) and moves
refused files out of the tree to get a verdict per file (#49). `findings/xm_pivot.py <fx>` prints one letter per ref:
`R` ran, `-` did not run, `X` refused, `U` lci filter `unknown` (lci runs it).
Minimal fixtures: `python findings/xm_mingen.py` writes `xm-min-null`, `xm-min-pat`, `xm-min-bad`; `python findings/xm_mingen.py many` writes
`xm-min-many` and `xm-min-ds`.

Reproduce any finding (from `D:\Coding\lci-difftest`): `python findings/xm_tool.py all <fixture>`, then `python findings/xm_pivot.py <fixture> --all`.
These fixtures need `xm_tool.py`, not `harness/difftest.py`: they push several refs and tags. All fx/xm-* branches and xm-* tags are deleted, so
`git clone -b fx/xm-...` fails until a fixture is published again (`xm_tool.py pub` makes fresh SHAs). The run URLs below stay valid.
Manual lci check in a published checkout: `lci plan --json` on the branch, `lci plan --json --tag <tag>` at a tag; read `filter` and `filter_notes`.

Not re-run here (covered by `zl.md` "Ruled out", MATCH): deleted and renamed files (`zl-chg`), more than 300 changed files (`zl-n301`, `zl-n3000`, `zl-n3001`).

## Fixtures run

| fixture | windows | linux |
|---|---|---|
| xm-fuzz (142 workflows x 15 refs) | 41 workflows differ (buckets below) | same as Windows |
| xm-many (1000/1001 empty commits, new + ff) | 2 diffs (1001 commits, paths: F8) | same |
| xm-min-null | 19 diffs (F1, F6) | same |
| xm-min-pat | 14 diffs (F2, F3, F7) | same |
| xm-min-bad | 31 diffs (F4, F5) | same |
| xm-min-ds | 6 diffs (F7) | same |
| xm-min-many | 5 diffs (F8) | same |


## 1. A null filter value (`branches: ~`, `paths: ~`, ...) is refused; GitHub reads it as "no filter". Empty lists `tags: []`, `tags-ignore: []`, `paths: []`, `branches-ignore: []` match nothing; GitHub reads them as "no filter" too

- OS: both. Fixture: `xm-min-null` (branch `fx/xm-min-null-b1` + tag `xm-min-null-v1`); also `xm-fuzz` (`b_null`, `b_ignnull`, `t_null`, `t_ignnull`, `p_null`, `p_ignnull`, `t_empty`).

```yaml
on:
  push:
    branches: ~        # same for branches-ignore, tags, tags-ignore, paths, paths-ignore
```
```yaml
on:
  push:
    tags: []           # same for tags-ignore, paths, branches-ignore
```

- Steps: `python findings/xm_mingen.py`, then `python findings/xm_tool.py all xm-min-null` (or in a checkout of the branch: `lci plan --json`, and `lci plan --json --tag xm-min-null-v1` at the tag).
- Expected (GitHub): every one of the 6 null files and all 5 empty-list files (`[]` for tags, tags-ignore, paths, paths-ignore, branches-ignore) run on the branch push AND on the tag push, as a workflow with only `on: push`.
  Branch push: `n_branches` https://github.com/sankalphs/lci-difftest/actions/runs/47747746550, `n_paths` https://github.com/sankalphs/lci-difftest/actions/runs/47747746467,
  `n_tags` https://github.com/sankalphs/lci-difftest/actions/runs/47747746409, `e_tags` https://github.com/sankalphs/lci-difftest/actions/runs/47747746295,
  `e_paths` https://github.com/sankalphs/lci-difftest/actions/runs/47747746315, `e_tagsign` https://github.com/sankalphs/lci-difftest/actions/runs/47747746399.
  Tag push: `n_branches` https://github.com/sankalphs/lci-difftest/actions/runs/47747760188, `e_branchesign` https://github.com/sankalphs/lci-difftest/actions/runs/47747760213,
  `e_tags` https://github.com/sankalphs/lci-difftest/actions/runs/47747760153.
- Actual (lci, both hosts):
  - null: `config.workflow_invalid` "on.push.branches: must be a glob pattern or a list of glob patterns" (each of the 6 keys). Because of #49 one such file stops the whole run.
  - `tags: []`: never runs (branch push: "tags: only tag pushes trigger this workflow"; tag push: "does not match []").
  - `tags-ignore: []` on a branch push and `branches-ignore: []` on a tag push: not run (the key makes the workflow tag-only / branch-only).
  - `paths: []` on a branch push: "no changed file matches []". (`paths-ignore: []` matches GitHub.)
- Likely cause: `internal/workflow/filterlist.go:24-35` `filterListError` refuses a null scalar (added for Sathvikar01/lci#553, which assumed GitHub refuses it).
  `internal/workflow/load.go:1382` `stringList` gives a non-nil empty slice for `[]`; `filter.go:141-142` (`hasBranch`/`hasTag`) and `:201`, `:215` then treat it as a filter.
  GitHub treats a null or empty list as an absent key.
- Duplicate check: #159 problem 2 is `branches: []` only (same cause for the empty lists; add the other 4 keys there). The null refusal is not filed.
  Sathvikar01/lci#553 (closed) item 2 claimed null should not be "an active empty filter"; its fix made it an error instead. Suggest a new issue for null (+ comment on #159 for the empty lists).

## 2. `\` + letter in a branch, tag or path pattern is a regex escape on GitHub (`\d`, `\D`, `\w`, `\x31`); lci reads it as the literal letter

- OS: both. Fixture: `xm-min-pat` (branch `fx/xm-min-pat-b1` adds `r/b1.txt`; tag `xm-min-pat-v1`); `xm-fuzz` `b_escd`, `b_escw`, `b_escx`, `p_escd`, `p_escw`, `p_escx`, `t_escd`.

```yaml
on:
  push:
    branches: ['fx/xm-min-pat-b\d']     # be_w: 'fx/xm-min-pat-\w1', be_x: 'fx/xm-min-pat-b\x31'
    # paths: ['r/b\d.txt']  pe_w: 'r/\w1.txt'  pe_x: 'r/b\x31.txt'  pe_D: 'r/\D1.txt' (published as pe_d.yml); 'r/b\d.txt' is xm-fuzz p_escd
    # tags: ['xm-min-pat-v\d']
```

- Expected (GitHub): all run. `be_d` https://github.com/sankalphs/lci-difftest/actions/runs/47747822652, `be_w` https://github.com/sankalphs/lci-difftest/actions/runs/47747822576,
  `be_x` https://github.com/sankalphs/lci-difftest/actions/runs/47747822689, paths `\D` https://github.com/sankalphs/lci-difftest/actions/runs/47747822583, paths `r/b\d.txt` (xm-fuzz `p_escd`, branch `fx/xm-p`) https://github.com/sankalphs/lci-difftest/actions/runs/47746397719,
  `pe_w` https://github.com/sankalphs/lci-difftest/actions/runs/47747822585, `pe_x` https://github.com/sankalphs/lci-difftest/actions/runs/47747822661,
  tag `te_d` https://github.com/sankalphs/lci-difftest/actions/runs/47747837064. In `xm-fuzz`, `fx/xm-\w1` also matched branch `fx/xm-e1` (`\w` = `e`).
  Controls that do not run on either side: `r/b\s1.txt` (no space), `r/b\\d.txt` (literal backslash).
- Actual (lci, both hosts): all skipped, e.g. "branches: fx/xm-min-pat-b1 does not match [fx/xm-min-pat-b\d]".
- Likely cause: `internal/workflow/filter.go:402-409` (`compileGlob`, `case '\\'`) quotes the next character. GitHub passes `\` + character into its .NET regex,
  so `\d`/`\D`/`\w`/`\s`/`\xNN` are classes or codes. This is also why `\a` (bell) does not match `a` on GitHub (#171 last part).
- Duplicate check: #171 names only `\a matches a` (paths). The false skips here (GitHub runs, lci does not) are not filed. Suggest a comment on #171
  or a new issue "backslash escapes in filter patterns are .NET regex escapes on GitHub".

## 3. A plain YAML number as a pattern (`paths: [1.10]`, `[0x10]`, `[1e3]`, `[010]`) is changed to its number text (`1.1`, `16`, `1000`, `10`); GitHub matches the source text

- OS: both. Fixture: `xm-min-pat` (`pn_*`; the branch adds files `1.10`, `0x10`, `1e3`, `010`); `xm-fuzz` `p_num`, `p_hex`, `p_exp`, `p_oct`.

```yaml
on:
  push:
    paths: [1.10]      # pn_hex: [0x10], pn_exp: [1e3], pn_oct: [010]
```

- Expected (GitHub): all 4 run: `pn_num` https://github.com/sankalphs/lci-difftest/actions/runs/47747822577, `pn_hex` https://github.com/sankalphs/lci-difftest/actions/runs/47747822659,
  `pn_exp` https://github.com/sankalphs/lci-difftest/actions/runs/47747822775, `pn_oct` https://github.com/sankalphs/lci-difftest/actions/runs/47747822664.
- Actual (lci, both hosts): skipped, "paths: no changed file matches [1.1]" / "[16]". (`paths: [true]` matches on both sides.)
- Likely cause: `internal/workflow/scalar.go:263` `canonScalars` rewrites every plain scalar outside `strategy.matrix` to GitHub's number text before the
  workflow is decoded. GitHub keeps the source text for `on:` filter patterns (same for branches/tags). Exclude `on.*.{branches,tags,paths}[-ignore]` (and probably
  `types`, `workflows`, cron) from the rewrite.
- Severity: low. Duplicate check: none (`paths number`, `YAML number pattern`); Sathvikar01/lci#447 (closed) is number-to-string in expressions.

## 4. More patterns GitHub refuses (branches/tags/paths), and GitHub refuses them on every push, also where the filter does not apply (#171 scope)

- OS: both. Fixture: `xm-min-bad` (branch `fx/xm-min-bad-b1`, tag `xm-min-bad-v1`); `xm-fuzz` `b_*`, `p_*`, `t_starplus`, `cal_bangcls`.

```yaml
on:
  push:
    branches: ['fx/xm-min-***']   # also 'fx/xm-min-*+', 'fx/xm-min-**+', 'fx/xm-min-bad-b++1', 'fx/xm-min-bad-b+?1',
                                  # 'fx/xm-min-bad-b?+1', 'fx/xm-min-*?', 'fx/xm-min-bad-[[:alpha:]]1', 'fx/xm-min-bad-b[\d]'
    # paths: ['n/***'] / ['n/x*+.txt'] / ['n/[!a].txt'];  tags: ['xm-min-*+']
```
- Expected (GitHub): the file is refused ("This run likely failed because of a workflow file issue", no jobs) on the branch push and on the tag push for
  each of these patterns: `***` https://github.com/sankalphs/lci-difftest/actions/runs/47747891008, `*+` https://github.com/sankalphs/lci-difftest/actions/runs/47747892319,
  `**+` https://github.com/sankalphs/lci-difftest/actions/runs/47747899294, `b++1` https://github.com/sankalphs/lci-difftest/actions/runs/47747896274,
  `b+?1` https://github.com/sankalphs/lci-difftest/actions/runs/47747900510, `b?+1` https://github.com/sankalphs/lci-difftest/actions/runs/47747897705,
  `*?` https://github.com/sankalphs/lci-difftest/actions/runs/47747908569, `[[:alpha:]]` https://github.com/sankalphs/lci-difftest/actions/runs/47747906957,
  `[\d]` https://github.com/sankalphs/lci-difftest/actions/runs/47747905549 (all `branches:`); paths `n/***` https://github.com/sankalphs/lci-difftest/actions/runs/47747894925,
  `n/x*+.txt` https://github.com/sankalphs/lci-difftest/actions/runs/47747893486; tags `xm-min-*+` https://github.com/sankalphs/lci-difftest/actions/runs/47747903003.
  A bad `paths:` pattern is refused on a tag push too (`n/[!a].txt` https://github.com/sankalphs/lci-difftest/actions/runs/47747922486), and a bad `branches:` pattern on a tag push
  (`b++1` https://github.com/sankalphs/lci-difftest/actions/runs/47747907425).
- Actual (lci, both hosts): no error. `*?`, `b+?1`, `[\d]`, `***` match (Go regexp: lazy `*?`/`+?`, class `[\d]`, `***` = `.*` + `[^/]*`); `*+`, `**+`, `++`, `?+`,
  `[[:alpha:]]` are `unknown` (Go regexp error) so the workflow runs. Patterns of a filter that does not apply (branch filters on a tag push, path filters on
  a tag push) are never checked, so the file runs or is skipped quietly.
- Likely cause: `internal/workflow/filter.go:366-420` `compileGlob` (Go regexp decides validity), `filter.go:145-147` and `:203-204` skip `badPattern` when
  the filter does not apply. GitHub validates every pattern of every filter when it loads the file.
- Duplicate check: #171 (paths `[!ab]`, `c??`, ...; comment adds branches `[!..]`). Same cause: suggest a comment on #171 with the new patterns
  (`***`, `*+`, `**+`, `++`, `+?`, `?+`, `*?`, `[[:alpha:]]`, `[\d]`) and the "refused even when the filter does not apply" rule.

## 5. Only-`!` lists for `paths` and `tags`, and `!` in `tags-ignore` (#47/#46 scope)

- OS: both. Fixture: `xm-min-bad` (`on_paths`, `on_tags`, `on_tagsign`); `xm-fuzz` `p_onlyneg`, `t_onlyneg`, `t_ignneg`.
- `paths: ['!nothere/**']`: GitHub does not run it on a branch push (not refused; only `ctl` and other runs exist for the SHA, run listing of
  `fx/xm-min-bad-b1` 926914f2e5) and runs it on a tag push (paths not evaluated) https://github.com/sankalphs/lci-difftest/actions/runs/47747926235.
  lci: filter `unknown` ("has no positive pattern"), so it runs on the branch push.
- `tags: ['!nomatch']`: GitHub never runs it (tag push run listing has no `on_tags` run); lci `unknown` -> runs on the tag push.
- `tags-ignore: ['xm-min-*', '!xm-min-bad-v*']`: GitHub runs it for tag `xm-min-bad-v1` (re-include) https://github.com/sankalphs/lci-difftest/actions/runs/47747926170; lci skips ("tags-ignore: xm-min-bad-v1 is ignored").
- Cause: `filter.go:152-153`, `:213-214` (`onlyNegated` -> unknown); `filter.go:161` `MatchAny` ignores `!` in `tags-ignore`.
- Duplicate check: #47 (branches only-`!`) and #46 (`!` in branches-ignore/paths-ignore). Suggest comments on #47 (paths, tags) and #46 (tags-ignore).

## 6. `types:` under `on.push`: GitHub accepts the file and never runs it; lci refuses the file (#158 scope)

- OS: both. Fixture: `xm-min-null` `s_types` (`push: {types: [created]}`); `xm-fuzz` `s_types`, `s_typesbr`.
- Expected (GitHub): no run and no refusal on the branch push or the tag push (run listings of `fx/xm-min-null-b1` 3602c1c5f0 and tag `xm-min-null-v1` have
  every other workflow, not `s_types`).
- Actual (lci): `config.workflow_invalid` "on.push: Unexpected value 'types'" (stops the whole run, #49).
- Duplicate check: #158 problem 2 (`push.unknownkey: x` accepted and RUN by GitHub). `types` is different: GitHub accepts it but the workflow never runs.
  Suggest a comment on #158.

## 7. `**/` needs a `/` boundary in lci; on GitHub it does not: `**/b1.txt` matches `r/xb1.txt`, `**/ain.js` matches `d/sub/main.js`, `k/**/` matches `k/a.txt`

- OS: both. Fixture: `xm-min-ds` (branch `fx/xm-min-ds-b1` adds `r/xb1.txt`, `d/sub/main.js`, `k/a.txt`); `xm-fuzz` `p_dotfiles` (`**/.*`), `p_dstarslash` (`w/**/`); `xm-min-pat` `pd_dstar`, `pt_dstar`, `pt_all`.

```yaml
on:
  push:
    paths: ['**/b1.txt']     # ds_ain: ['**/ain.js'], ds_mid: ['r/**/b1.txt'], ds_dot: ['**/.txt'], ds_trail: ['k/**/']
    # branches: ['**/b1']     (dsb_suffix, branch fx/xm-min-ds-b1)
```

- Expected (GitHub): all run. `ds_suffix` https://github.com/sankalphs/lci-difftest/actions/runs/47748735259, `ds_ain` https://github.com/sankalphs/lci-difftest/actions/runs/47748734972,
  `ds_mid` https://github.com/sankalphs/lci-difftest/actions/runs/47748735021, `ds_dot` https://github.com/sankalphs/lci-difftest/actions/runs/47748734957,
  `ds_trail` https://github.com/sankalphs/lci-difftest/actions/runs/47748735028, branches `**/b1` https://github.com/sankalphs/lci-difftest/actions/runs/47748735106.
  Controls (same on both sides): `**/xb1.txt`, `d/**/main.js`, `**b1.txt`, `d/su**/main.js`, `**/a.txt` run; `zz/**/` does not.
  `xm-min-pat`: `**/.*` runs for a push that changes only `r/b1.txt`, `n/x.txt`, ... (https://github.com/sankalphs/lci-difftest/actions/runs/47747822681), while `.*`, `n/.*`, `**/.x` do not.
  So on GitHub `**/` behaves as `**` (any text, `/` optional), not "zero or more whole directories".
- Actual (lci, both hosts): skipped, "paths: no changed file matches [**/b1.txt]"; `k/**/`: no match; `**/.*` matches only dot files.
- Likely cause: `internal/workflow/filter.go:374-381` (`compileGlob`): `**/` becomes `(?:.*/)?` (whole directories). GitHub's result fits `.*` for `**`
  and an optional `/` after it.
- Effect: a false skip, so `lci push` can be green while GitHub runs (and may fail) the workflow. Common patterns such as `**/main.js` or `**/test_*.py` hit it
  whenever another file name ends with the same text.
- Duplicate check: none (`double star`, `globstar`, `**/`) on sankalphs/lci and Sathvikar01/lci. zl.md "Ruled out" tested `**/*.js` and `**/guide/**`,
  which cannot show the difference. Worth a new issue.

## 8. A push of more than 1000 commits: lci runs every path-filtered workflow; GitHub still applies the path filters

- OS: both. Fixtures: `xm-min-many` (fast-forward pushes onto `fx/xm-min-many-*`: 1001 commits that each add `n/<k>.txt`, and 3000 empty commits), `xm-many` (1000 and 1001 empty
  commits, new branch and fast-forward).

```yaml
on:
  push:
    paths: ['nothere/**']        # m_ign: paths-ignore: ['**'];  m_first: paths: ['n/0.txt']
```

- Expected (GitHub): `m_paths` and `m_ign` do not run for 1001 or 3000 commits; `m_first` runs only when `n/0.txt` changed. Run listing of `fx/xm-min-many-c1001`
  (4aa27fb794): `ctl` https://github.com/sankalphs/lci-difftest/actions/runs/47749946994 and `m_first` https://github.com/sankalphs/lci-difftest/actions/runs/47749947189 only.
  `fx/xm-min-many-e3000` (09c12a107e): `ctl` https://github.com/sankalphs/lci-difftest/actions/runs/47749988408 only. `xm-many` 1001 commits: `ctl` only
  (https://github.com/sankalphs/lci-difftest/actions/runs/47747397981 new branch, https://github.com/sankalphs/lci-difftest/actions/runs/47747427325 fast-forward).
- Actual (lci, both hosts): all path-filtered workflows run, "paths: the push has more than 1000 commits; GitHub runs the workflow without path filters"
  (`changed_files` 1001 / 0 are known). 1000 commits match GitHub.
- Likely cause: `internal/git/git.go:324-340` (`PushCommitLimit`, `ExceedsPushLimit`) and `internal/workflow/filter.go:205-206`. The rule came from
  GitHub's docs ("If you push more than 1,000 commits ... the workflow will always run") via Sathvikar01/lci#183 (closed), with no GitHub run. On GitHub today
  the filter is applied to the diff.
- Severity: low (extra local runs, possible false red). Duplicate check: none on sankalphs/lci; Sathvikar01/lci#183 introduced the rule.

## Matched (no finding)

- Branch names with `/`, upper case (`FX/XM-*` and `fx/xm-case` do not match `fx/xm-Case`, also on Windows), `é` NFC vs NFD (no normalization), emoji with
  `+`/`?`, names with `+.@#`; `refs/heads/...`, leading `/`, trailing `/`, `./`, leading/trailing space: no match on both sides.
  Literal `(`, `|`, `{1,2}`, `$`, `^`, `.`; `fx/*` vs `fx/xm-a/b`; `**`; `!` order (`!x` first, `!!x`, `! x`, re-include after `!`); scalar `branches: fx/xm-*`;
  `[1, "fx/**"]` / `[true, ...]`; `[a-c]` / `[^a]` classes; leading `?`/`+`.
- Tags: annotated and plain, `/` in the name, case, `é`; `tags` + `branches`, branch-only filters skip tag pushes, tag-only filters skip branch pushes,
  `branches-ignore: ['**']` + `tags`, paths not evaluated for tags (`tags` + `paths`, `paths` alone). `xm-*` does not match `xm-rel/v2`.
- `on:` shapes: `on: push`, `[push]`, `push:` null, `push: {}`, `[push, pull_request]`, `pull_request` filters beside `push`.
- `branches` + `branches-ignore`, `tags` + `tags-ignore`, `paths` + `paths-ignore` together: refused by both.
- Paths: empty commit on a new branch and on a fast-forward push (no path workflow runs), fast-forward push diff, dot dirs, spaces, unicode,
  `+` in names, `(1)`, `[[:alpha:]]` refused, 1000 commits.
- GitHub sometimes listed no run for a refused file on one ref (`bb_both` on `fx/xm-😀😀`, `b_qq`, `b_dcls`, `b_trip`, `bp_posix` once each); the same file was refused on every other ref, so these are dropped runs, not a difference.

## API evidence for "did not run" (F5, F6, F8)

Command: `gh api "repos/sankalphs/lci-difftest/actions/runs?head_sha=<sha>&per_page=100"` (collected twice, the second time after all refs were deleted; same result).

| ref | sha | total_count | workflows with a run |
|---|---|---|---|
| fx/xm-min-bad-b1 | 926914f2e5e74abdb0510b956d1bb6074496eb83 | 14 | bb_* (9, refused), bp_bangcls, bp_starplus, bp_trip, bt_starplus (refused), ctl. No `on_paths`, `on_tags`, `on_tagsign` (F5). `bp_posix` also missing (refused on the tag push and in xm-fuzz on every ref). |
| xm-min-bad-v1 | 09d8f813f6702d54053a963c5c53c08c0d239bd3 | 17 | the 13 refused files + bp_posix, ctl, on_paths, on_tagsign. No `on_tags` (F5). |
| fx/xm-min-null-b1 | 3602c1c5f0615718acac71438b0ffe1bdbd32f5b | 12 | ctl, e_* (5), n_* (6). No `s_types` (F6). |
| xm-min-null-v1 | e81176cf11f2d42dbcdc3b0c79443bd1f3a91d55 | 12 | same 12. No `s_types` (F6). |
| fx/xm-min-many-c1001 | 4aa27fb79487702f1aa56c507673c83499ee58be | 2 | ctl, m_first. No `m_paths`, `m_ign` (F8). |
| fx/xm-min-many-e3000 | 09c12a107ec74b0808a0e9a6d3442b6e11b27780 | 1 | ctl (F8). |
| fx/xm-mf1001 | 546b7fa35806149775e0d6f67946baba3377542b | 1 | ctl (F8). |

Cleanup: every fx/xm-* branch and xm-* tag is deleted (`git ls-remote origin | grep -ci xm` = 0). Run listings stay queryable by SHA.
