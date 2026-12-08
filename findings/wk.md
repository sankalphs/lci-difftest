# WK: actions/checkout inputs and what later steps see (lci 5b2d0a9)

Child WK. Area: actions/checkout v4/v5 inputs and the git state that later steps see. All 5 findings are
confirmed on Windows and WSL Ubuntu-26.04 and on a minimal fixture. All are isolated-leg only (`--isolate`,
`--hosted`, `isolate: true`, and `lci push`, which isolates by default, ADR 0109); the shared workspace ignores
these inputs by design (ADR 0040).

## 1. (low) --isolate: checkout `persist-credentials` with a value other than `false` (`nope`, `no`) writes the extraheader; GitHub persists only for `true`

- OS: both. lci: 5b2d0a9 (Windows and WSL). Severity: low (security-adjacent: a credential the workflow meant to
  drop stays in `.git/config`).
- Needs a GITHUB_TOKEN secret in lci (`--secret GITHUB_TOKEN` or a secret file); without it lci writes nothing and
  gives a note.
- Minimal workflow (fixture `fixtures/wk-pc`, branch fx/wk-pc):
  ```yaml
  on: push
  jobs:
    pc:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
          with:
            persist-credentials: 'nope'
        - run: echo "n=$(git config --local --get-regexp '^http\..*\.extraheader$' | wc -l)"   # GitHub 0, lci 1
  ```
- Steps: `python harness/difftest.py all wk-pc` (lci_args `--isolate --parallel 1 --secret-file ci/dummy.env`;
  the file holds a dummy token). By hand: `GITHUB_TOKEN=dummy lci run --isolate --secret GITHUB_TOKEN --json`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47995786394): actions/checkout v4 reads
  `persist-credentials` as `(getInput(...) || 'false').toUpperCase() === 'TRUE'` (action.yml default `true`).
  `'nope'` and `'no'` are false: 0 extraheader entries after the step (fresh job `fn`=0; re-checkouts `pc_nope`=0,
  `pc_no`=0). Default gives 1, `false` gives 0.
- Actual (lci, both hosts): 1 entry for `nope` and `no` (`fn`=1, `pc_nope`=1, `pc_no`=1). Default and `false` match.
- Effect: with a value such as `persist-credentials: no` GitHub drops the credential and lci keeps it. A later
  step that pushes or uploads the workspace can pass locally and fail (or behave differently) on GitHub.
- Likely cause: `internal/shims/fresh.go:270` `!strings.EqualFold(c.Input("persist-credentials"), "false")`; the
  action treats only `true` (any case) as on. Same class as Sathvikar01/lci#906 (`clean`, fixed at `fresh.go:126`).
- Duplicates: none (searched `persist-credentials`, `checkout boolean` in both repos). Sathvikar01/lci#906 is the
  `clean` sibling; Sathvikar01/lci#547 is about the case of `True`.

## 2. --isolate: the shallow checkout reads every object of the local repository (alternates): `git diff <before> HEAD`, `git cat-file`, `git log <sha>` of commits outside `fetch-depth` pass; GitHub fails "bad object" (false green, also for `lci push`)

- OS: both. lci: 5b2d0a9 (Windows and WSL). Severity: high (false green on a very common step; `lci push` posts a
  green status).
- Minimal workflow (fixture `fixtures/wk-min-before`, branch fx/wk-min-before; `u_pub.py` plan `ff`: the branch is
  first pushed at an older commit, then fast-forwarded, so `github.event.before` is a real commit on both sides):
  ```yaml
  on:
    push:
      branches: ['fx/**']
  jobs:
    changed:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
        - run: git cat-file -t '${{ github.event.before }}' || echo missing   # GitHub missing, lci commit
        - run: git diff --name-only ${{ github.event.before }} ${{ github.sha }}   # GitHub exit 128, lci passes
  ```
- Steps: `python harness/u_pub.py all wk-min-before`. Any repo by hand: push a commit, add one more commit,
  then `lci run --isolate --json` (or `lci push --json`).
- Expected (GitHub): with the default `fetch-depth: 1` the clone has one commit. Any other commit is missing:
  `git cat-file -t <sha>` fails; `git diff <sha> HEAD`, `git log -1 <sha>` and `git show <sha>:<file>` exit 128
  (`fatal: bad object`). The step needs `fetch-depth: 0`.
  - https://github.com/sankalphs/lci-difftest/actions/runs/47996235195 (wk-min-before: `before_type`=missing, job
    `changed` fails with exit 128 on ubuntu and windows).
  - https://github.com/sankalphs/lci-difftest/actions/runs/47996198999 (wk-alt2: base commit ffe80784 on branch
    fx/wk-base; `cat_t`=missing, `diff_rc`/`log_rc`/`show_rc`=128, the planted `changed` job fails with 128; the
    same with a second checkout@v5 with `fetch-depth: 2`, which runs the real `git fetch` path, not `fastFetch`).
- Actual (lci `--isolate`, Windows and WSL): `before_type`=commit; `git diff` lists
  `data/del.txt,data/mod.txt,data/side.txt,data/sub/deep.txt`; job `changed` passes. wk-alt2: `cat_t`=commit,
  `log_rc`/`show_rc`=0, `diff_rc`=1 (differences found), planted `changed` job passes. `--is-shallow-repository`
  and `rev-list --count HEAD` match GitHub, so the clone looks shallow, but every commit of the source repository
  (all branches the user fetched) is readable by SHA. `.git/objects/info/alternates` exists only in lci.
- Effect: a job that diffs against `github.event.before`, a PR base SHA or a recorded release SHA without
  `fetch-depth: 0` passes locally and fails on GitHub. ADR 0082 made the fresh checkout for this class (steps that
  count commits or read `HEAD~1` passed locally, lab c20/g03); the alternates (Sathvikar01/lci#54, ADR 0082
  consequences, ADR 0124 `fastFetch`) reopened it for access by SHA. No ADR accepts it: ADR 0082/0124 describe
  the alternates only as a speed measure, and ADR 0122 only says that a gc in a slot is "not visible as history".
- Likely cause: `internal/shims/fresh.go:160` `shareObjects` (`fresh.go:340-361`) writes
  `objects/info/alternates` to the source `.git/objects` for every new isolated clone; `fastFetch`
  (`fresh.go:382`) depends on it.
- Duplicates: none. Sathvikar01/lci#54 (closed) added the alternates for speed; #225 is about a shallow source.
  Searched "alternates", "shallow object", "bad object", "isolate shallow", "fetch-depth history" in both repos and
  `findings/*.md`.

## 3. --isolate: checkout `sparse-checkout-cone-mode` with a value other than `false` (`nope`, `0`, `no`) uses cone mode; GitHub uses non-cone (only `true` is cone) (false green)

- OS: both. lci: 5b2d0a9 (Windows and WSL). Severity: medium (false green; uncommon input values).
- Minimal workflow (fixture `fixtures/wk-min-cone`, job `nope`):
  ```yaml
  on: push
  jobs:
    nope:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
          with:
            sparse-checkout: src
            sparse-checkout-cone-mode: 'no'
        - run: ls                      # GitHub: src ; lci: README.txt difftest.json src
        - run: test -f README.txt      # planted: GitHub fails (exit 1), lci passes
  ```
- Steps: `python harness/difftest.py all wk-min-cone` (lci_args `--isolate --parallel 1`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47996425508 job `nope`, and
  https://github.com/sankalphs/lci-difftest/actions/runs/47996198999 job `cone` with `'nope'` and `'0'`):
  actions/checkout reads `(getInput('sparse-checkout-cone-mode') || 'true').toUpperCase() === 'TRUE'`. Other
  values give non-cone mode: `src` goes to `.git/info/sparse-checkout`, the tree holds only `src/`
  (`no_files`=`src,`), `core.sparseCheckoutCone` unset; the planted step fails.
- Actual (lci, both hosts): `git sparse-checkout set -- src` (cone): root files too
  (`README.txt,difftest.json,src,`), `core.sparseCheckoutCone`=true; the planted step passes.
- Likely cause: `internal/shims/fresh.go:490` `!strings.EqualFold(strings.TrimSpace(coneMode), "false")`; cone
  should be only `true` (any case) or empty.
- Duplicates: none ("cone-mode", "sparse-checkout" in both repos; #147 is `filter:`).

## 4. (low) --isolate: a non-cone sparse checkout after a cone one replaces `.git/info/sparse-checkout`; actions/checkout appends to it (git then drops cone matching, the old patterns stay)

- OS: both. lci: 5b2d0a9. Severity: low (unusual sequence).
- Minimal workflow (fixture `fixtures/wk-min-cone`, job `mixed`):
  ```yaml
  steps:
    - uses: actions/checkout@v4
      with:
        sparse-checkout: src
    - uses: actions/checkout@v4
      with:
        sparse-checkout: docs
        sparse-checkout-cone-mode: false
    - run: ls      # GitHub: README.txt difftest.json docs src ; lci: docs
  ```
- Steps: `python harness/difftest.py all wk-min-cone`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47996425508 job `mixed`; also
  run 47996198999 job `cone2`): the action runs `git config core.sparseCheckout true` and appends `\ndocs\n` to the
  file (`sparseCheckoutNonConeMode`); git warns `unrecognized pattern: 'docs'` / `disabling cone pattern matching`.
  The file has 4 patterns (`/*`, `!/*/`, `/src/`, `docs`); the tree is `README.txt,difftest.json,docs,src,`.
- Actual (lci, both hosts): the file is rewritten with `docs` only (1 line); the tree is `docs,`.
  `core.sparseCheckoutCone` is `true` on both.
- Likely cause: `internal/shims/fresh.go:501` `os.WriteFile` (overwrite), not an append.
- Duplicates: none.

## 5. (low) --isolate: after a sparse checkout, a later checkout without sparse-checkout leaves `extensions.worktreeConfig=true`; actions/checkout unsets it

- OS: both. lci: 5b2d0a9. Severity: low (config value only).
- Minimal workflow (fixture `fixtures/wk-min-cone`, job `wtc`):
  ```yaml
  steps:
    - uses: actions/checkout@v4
      with:
        sparse-checkout: src
    - uses: actions/checkout@v4
    - run: git config --get extensions.worktreeConfig || echo unset   # GitHub unset, lci true
  ```
- Steps: `python harness/difftest.py all wk-min-cone`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47996425508 job `wtc`; also run
  47996198999 job `sparse2`): `disableSparseCheckout` runs `git sparse-checkout disable` and then unsets
  `extensions.worktreeConfig`: `wtc`=unset.
- Actual (lci, both hosts): `true` (only `git sparse-checkout disable`, `fresh.go:139`).
- Effect: small; later steps see per-worktree config turned on (`git config` reads `config.worktree`).
- Duplicates: none. Could also go as a comment on #69 (fresh checkout git config), see Comment candidates.

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| wk-base | no workflows; base commit ffe807845c45e09965cb989388071771c15fb299 on fx/wk-base | | no run |
| wk-alt | not compared: my YAML error (unquoted `: ` in a step name); lci and GitHub both refused it. Renamed wk-alt2 | | https://github.com/sankalphs/lci-difftest/actions/runs/47995781169 |
| wk-pc (--isolate, dummy GITHUB_TOKEN) | 3 diffs (finding 1) | 3 diffs (finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/47995786394 |
| wk-alt2 (--isolate) | 20 diffs (findings 2-5) | 20 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47996198999 |
| wk-min-before (--isolate, u_pub plan ff) | 5 diffs (finding 2) | 5 diffs (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47996235195 |
| wk-min-cone (--isolate) | 6 diffs (findings 3, 4, 5) | 6 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47996425508 |

5 fixtures compared (wk-base has no workflows); none fully matched (each was built to probe a lead).

## Comment candidates

- **#69** (fresh checkout git config): alternative home for finding 5 (`extensions.worktreeConfig` left set after
  a sparse then plain checkout). The orchestrator can choose a new issue or a comment.

## Notes

- Findings 1 and 3 are the same class as Sathvikar01/lci#906 (`clean`): the shim reads a boolean input as
  `!= "false"`, the action as `== "true"` (with its default). The other checkout booleans in the shim
  (`fetch-tags`, `lfs`, `submodules`, `clean`) already use the action's rule (code read: `fresh.go`,
  `checkout.go:215`).
- Source lines are from the D:\Coding\lci checkout at f12488c8; the tested build is 5b2d0a9. The only later commit
  to `internal/shims/fresh.go` (2713cb46, clean-tree overlay) does not touch the cited code.
- wk-alt (first try) had an unquoted `: ` in a step name; both sides refused it; renamed to wk-alt2.
- The first harness run was cut by a T3 server restart before its GitHub step; `gh` and `compare` were rerun for
  wk-pc. `findings/out_wk_1.log` is empty for that reason.
- WSL ran for every fixture. WSL had no `/tmp/lci-slots` left after the runs.
- Left behind: branches fx/wk-base (base commit for wk-alt2, keep), fx/wk-alt (broken YAML), fx/wk-alt2, fx/wk-pc
  (holds `ci/dummy.env` with a dummy token value), fx/wk-min-before (+ fx/wk-min-before-base, -side; keep),
  fx/wk-min-cone; fixture folders, `out/wk-*`, `findings/out_wk_{1,2,3}.log`. No wk-* tags were pushed.
  Deleted: the Windows clones (`%TEMP%\lci-difftest-work\fx_wk-*`), the WSL clones (`~/difftest-work/fx_wk-*`)
  the 13 `%TEMP%\lci-slots` entries of wk runs, and the 5 `%TEMP%\umsg-*` dirs plus 1 `ufx-*` dir of the
  wk-min-before publish (11:11 local). Empty `%TEMP%\fx-*`/`ufx-*` dirs from 10:00-11:10 could not be attributed
  (other children publish too) and were left.

## Checked and matching

- wk-alt2 `probe`: `--is-shallow-repository` (true for checkout v4; false for the second checkout@v5 with
  `fetch-depth: 2` on this root commit) and `rev-list --count HEAD` (1); HEAD = GITHUB_SHA.
- wk-alt2 `changed_full` (`fetch-depth: 0` fetches the base branch: `changed_src`=2) on both.
- wk-alt2 `sparse2`: after a cone `src` checkout, files (`README.txt,difftest.json,src,`) and
  `extensions.worktreeConfig` (true); after a plain re-checkout, files and skip-worktree count 0.
- wk-alt2 `cone2`: first checkout files; `core.sparseCheckoutCone` (true) after the mixed sequence.
- wk-min-before `changed_full` (`fetch-depth: 0`): the same changed files on both.
- wk-pc: `persist-credentials` default (1 entry) and `false` (0) on both.

## Ruled out

- Not repeated (covered by YH, YV, XU, ZC, U and filed issues): `fetch-depth`/`fetch-tags` counts (#120, #121,
  #341), `ref:` forms (#337, #338, #146, #67), `clean: false`, `path:` forms, `set-safe-directory`, `filter:`
  (#147), LFS (#287; WSL has no git-lfs), submodules (U, XU, YV, #389), `repository:` naming another repo (listed gap
  `unsupported:checkout-other-repo`, ADR 0040), shared-workspace history/tags/credentials (ADR 0040 design).
- wk-alt2 `sparse2` fails on both sides: my `git sparse-checkout list` exits non-zero under `bash -e` when the
  checkout is not sparse. Fixture error, not lci.
