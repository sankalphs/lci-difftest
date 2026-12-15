# QJ findings: git state and file bytes that actions/checkout leaves in the workspace

lci builds: Windows `lci` and WSL `~/.local/bin/lci` = main 138b83f2 (`lci 0.0.0-dev+138b83f2`). Source checked at
main e363bbc7: `internal/shims/fresh.go` did not change after 138b83f2. Source read at 5b2d0a9 (`git show 5b2d0a9:internal/shims/fresh.go`): `gitModes(dir)` after the
checkout and `addExtraheader` with no removal are there too, so no finding is a regression.
Shared workspace (no `--isolate`): git state and file bytes are the user's tree (ADR 0040). This wave tests `--isolate`.

## 1. (Linux) --isolate: a second actions/checkout chmods every file to 0644/0755, also untracked files kept by `clean: false` and tracked files a step set to 0600

- OS: Linux (the code runs only when the host is not Windows). lci 138b83f2; same code at 5b2d0a9 (source read) and e363bbc7.
- ADR 0082 says: "After a fresh checkout on Linux and macOS, files are 0644 (0755 with the exec bit in git) and
  directories 0755". This is correct for the files that the checkout writes. But lci also changes files that the
  checkout does not write. A second checkout into the same clone walks the whole checkout directory and runs chmod on
  each entry.
- GitHub (qj-modes, run https://github.com/sankalphs/lci-difftest/actions/runs/49445192222, job `modes`): after
  `checkout@v4` with `clean: false`, a step's untracked `u600.txt` stays 600, `u777.txt` 777, `u444.txt` 444, dir
  `ud700` 700, ignored `build.log` 600. A tracked `data/t.txt` that a step set to 600 stays 600; `data/run.sh` 700 stays
  700; the tracked dir `data` 700 stays 700. After a default (`clean: true`) checkout, tracked `data/t.txt` 600,
  `data/r.txt` 444 and `data` 700 also stay (git reset --hard does not write a file whose content did not change).
  Job `nested`: a `path: sub` clone, then a root checkout with `clean: false`: `sub/data/t.txt` set to 600 stays 600.
- Actual (lci, WSL): every one of these is 644 or 755 (`u777.txt` 755, `u444.txt` 644, `ud700` 755, `data/t.txt` 644,
  `data/r.txt` 644, `data` 755, `sub/data/t.txt` 644). In lci only (GitHub has no pack file there): the pack files in `sub/.git/objects/pack` change from 444 to 644.
- Minimal fixture: `qj-min-modes`, run https://github.com/sankalphs/lci-difftest/actions/runs/49445889022:
  `untracked` GitHub 600, lci 644; `tracked` GitHub 600, lci 644.
- Repro: `python harness/difftest.py all qj-min-modes` (lci_args `--isolate --parallel 1`). By hand on Linux:
  `lci run --isolate --json` in a clone of the workflow below.
- Minimal workflow:
  ```yaml
  jobs:
    modes:
      runs-on: ubuntu-latest
      steps:
        - uses: actions/checkout@v4
        - run: |
            echo u > untracked.txt
            chmod 600 untracked.txt t.txt     # t.txt is tracked
        - uses: actions/checkout@v4
          with:
            clean: false
        - run: |
            echo "DIFF::untracked=$(stat -c %a untracked.txt)"   # GitHub 600, lci 644
            echo "DIFF::tracked=$(stat -c %a t.txt)"             # GitHub 600, lci 644
  ```
- Likely cause: `internal/shims/fresh.go:451-457` calls `gitModes(dir)` after every checkout, also a checkout into an
  existing clone (`existing`) and with `clean: false`. `gitModes` (`fresh.go:1051`) walks the whole directory (only the
  root `.git` is skipped, so a nested clone's `.git` is changed too) and runs chmod 0644/0755 on all files and
  directories. A fix could limit the walk to a new clone or a reused slot, or to the paths that git wrote.
- Effect: a private key or a credentials file that a step made with mode 0600 becomes 0644 after a later checkout,
  so `ssh -i` refuses it ("UNPROTECTED PRIVATE KEY FILE") in lci only (false red). A step that relies on a 0444
  (read-only) file or a 0700 directory sees another mode (false green or false red).
- Severity: low (needs a second checkout into the same clone after a step changed modes).
- Duplicate check: no issue about modes after a second checkout (`chmod`, `file mode`, `0600`; also Sathvikar01/lci). Near: #502 and #325
  (actions/cache restore modes), #428 (read-only dir in a slot), #623 (Windows read-only attribute in a slot).

## 2. --isolate: actions/checkout@v6 with persist-credentials writes the extraheader into `.git/config`; v6 puts it in a RUNNER_TEMP file that `includeIf` loads

- OS: both. lci 138b83f2; same code at 5b2d0a9 (source read) and e363bbc7. Needs a GITHUB_TOKEN secret in lci (else lci writes
  nothing, ADR 0082).
- GitHub (qj-cred, run https://github.com/sankalphs/lci-difftest/actions/runs/49445201333, job `v6`, both OSes):
  after `actions/checkout@v6` (default persist-credentials), `grep -c extraheader .git/config` is 0,
  `git config --local --get-regexp '^http\..*\.extraheader$'` gives 0 keys, and `.git/config` has 4
  `includeIf.gitdir:` keys (`<workspace>/.git`, `<workspace>/.git/worktrees/*`, `/github/workspace/.git`,
  `/github/workspace/.git/worktrees/*`). They point to `RUNNER_TEMP/git-credentials-<uuid>.config` (1 such file).
  `git config --get-regexp` with includes still finds 1 extraheader. The same after a second `checkout@v6`. v4 and v5
  put the extraheader in `.git/config`, as lci does (those jobs match).
- Actual (lci, both hosts): v6 is the same as v4: `.git/config` has the extraheader (1), no `includeIf` key, no
  `git-credentials-*` file in RUNNER_TEMP.
- Minimal fixture: `qj-min-v6cred`, run https://github.com/sankalphs/lci-difftest/actions/runs/49445902567:
  `in_git_config` GitHub 0, lci 1; `includeif` GitHub 4, lci 0 (both OSes). `seen_by_git` is 1 on both.
- Repro: `python harness/difftest.py all qj-min-v6cred` (lci_args `--isolate --parallel 1 --secret-file ci/dummy.env`,
  the file holds a dummy token). By hand: `GITHUB_TOKEN=dummy lci run --isolate --secret GITHUB_TOKEN --json`.
- Minimal workflow:
  ```yaml
  jobs:
    v6:
      runs-on: ubuntu-latest   # windows-latest the same
      defaults:
        run:
          shell: bash
      steps:
        - uses: actions/checkout@v6
        - run: |
            echo "DIFF::in_git_config=$(grep -c -i extraheader .git/config)"   # GitHub 0, lci 1
            echo "DIFF::includeif=$(git config --local --name-only --get-regexp '^includeif\.' | wc -l | tr -d ' ')"  # GitHub 4, lci 0
  ```
- Likely cause: `internal/shims/fresh.go:467-474` calls `addExtraheader` (`fresh.go:1080`) for every tag; it appends
  the `[http "<server>/"] extraheader` section to `.git/config`. There is no v6 branch (`actionMajor(c.Uses) >= 6`) as
  there is for `fetch-tags` (`fresh.go:154`). `prepareClone` (`fresh.go:553`) also does not remove v6 `includeIf`
  keys.
- Effect: in lci the token is in the workspace's `.git/config` for v6 too. A step that uploads or archives the
  workspace with `.git` (upload-artifact, a docker build context, a tarball) carries the token in lci, not on GitHub.
  A check that `.git/config` has no credentials passes on GitHub and fails in lci.
- Severity: low-medium (only with a GITHUB_TOKEN secret; the token then sits where v6 promises it is not).
- Duplicate check: no issue about v6 credentials (`includeIf`, `credentials file`, `checkout v6`; also Sathvikar01/lci).
  #450 (closed) is the persist-credentials value rule only. An earlier wave saw the v6 `includeIf` form but ran
  without a GITHUB_TOKEN secret, where lci writes nothing by design.

## 3. --isolate: the checkout extraheader is never removed (no post step); the GITHUB_TOKEN stays in the kept slot's `.git/config` after the run

- OS: both. lci 138b83f2; same code at 5b2d0a9 (source read) and e363bbc7. Needs a GITHUB_TOKEN secret in lci.
- GitHub: actions/checkout v4/v5 run a post step that unsets `http.https://github.com/.extraheader` (log of qj-cred
  run https://github.com/sankalphs/lci-difftest/actions/runs/49445201333: `git config --local --unset-all
  http.https://github.com/.extraheader`; v6 removes its `includeIf` keys and the credentials file). A post step that
  runs after it sees no extraheader.
- Actual (lci): the checkout shim has no post step. The extraheader stays in `.git/config` for the rest of the job,
  also for later post steps. After the run, the kept stable slot holds it on disk: after the qj-cred run on the
  Windows host, the base64 `x-access-token:<dummy token>` value was in
  `%TEMP%\lci-slots\<key>\w\fx_qj-cred-62c84200\.git\config` of 3 slots (jobs v4, v5, v6); in WSL it was in
  `/tmp/lci-slots/<key>/w/<repo>/.git/config` of 2 slots (qj-min-credpost, qj-min-v6cred). ADR 0034 tells users to
  pass a real token (`GITHUB_TOKEN=$(gh auth token) lci run --secret GITHUB_TOKEN`); that token then stays in the
  user's temp directory until the next run of the same leg scrubs the slot, or for ever. ADR 0034 says no secret
  value is in the run directory; the slot is outside it.
- Minimal fixture: `qj-min-credpost`, run https://github.com/sankalphs/lci-difftest/actions/runs/49445908347: a local
  node action used before the second checkout has a post step that runs after the checkout's post step.
  `post_xh` GitHub 0, lci 1 (both OSes). Controls `main_xh` 0 and `job_xh` 1 match.
- Repro: `python harness/difftest.py all qj-min-credpost` (lci_args `--isolate --parallel 1 --secret-file
  ci/dummy.env`). Then search `%TEMP%\lci-slots\*\w\*\.git\config` for `extraheader`.
- Minimal workflow:
  ```yaml
  jobs:
    post:
      runs-on: ubuntu-latest   # windows-latest the same
      defaults:
        run:
          shell: bash
      steps:
        - uses: actions/checkout@v4
          with:
            persist-credentials: false
        - uses: ./act        # node20 action; post.js prints DIFF::post_xh=<count of "extraheader" in .git/config>
        - uses: actions/checkout@v4
        - run: echo "DIFF::job_xh=$(grep -c -i extraheader .git/config)"   # 1 on both
  ```
  `act/action.yml`: `runs: {using: node20, main: main.js, post: post.js}`; `post.js`:
  `console.log('DIFF::post_xh=' + (require('fs').readFileSync('.git/config','utf8').match(/extraheader/gi)||[]).length)`
  (GitHub 0, lci 1).
- Likely cause: `internal/shims/fresh.go:467-474` writes the extraheader; no shim post step (or end-of-leg cleanup)
  removes it. The slot is kept by design (ADR 0122), so its `.git/config` stays on disk.
- Severity: medium (a real token stays on disk in plain base64 after the run; the post-step difference itself is
  rare).
- Duplicate check: no issue about the extraheader after the job or the token in a slot (`extraheader`,
  `persist-credentials`, `credentials`).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| qj-modes (--isolate) | MATCH (stat steps gated to Linux) | 16 diffs: mode reset (+ `n0_pack`/`n1_pack`, see Notes) | https://github.com/sankalphs/lci-difftest/actions/runs/49445192222 |
| qj-cred (--isolate, dummy GITHUB_TOKEN) | v6 diffs: v6 credentials; `core.symlinks` in names (environment) | v6 diffs: v6 credentials | https://github.com/sankalphs/lci-difftest/actions/runs/49445201333 |
| qj-bytes (--isolate) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49445255574 |
| qj-min-modes (--isolate) | (ubuntu only) | mode reset | https://github.com/sankalphs/lci-difftest/actions/runs/49445889022 |
| qj-min-v6cred (--isolate, dummy token) | v6 credentials | v6 credentials | https://github.com/sankalphs/lci-difftest/actions/runs/49445902567 |
| qj-min-credpost (--isolate, dummy token) | extraheader not removed | extraheader not removed | https://github.com/sankalphs/lci-difftest/actions/runs/49445908347 |
| qj-slot (--isolate) | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/49445916701 |

## Comment candidates

None.

## Notes

- The dummy token is `ci/dummy.env` in qj-cred, qj-min-v6cred and qj-min-credpost (not a real credential).
- qj-modes `nested`: on GitHub `sub/.git/objects/pack/*.pack` does not exist (the depth-1 fetch stores loose
  objects); lci packs the shallow clone (`ownObjects`, #451 fix), so a pack file exists. Only `git count-objects`
  shows it; not reported.
- GitHub quirk: on windows-latest, `checkout@v6` with `persist-credentials: false` after two persisted v6 checkouts
  left 2 `includeIf` keys (Linux 0). This is actions/checkout behaviour, not compared.
- Planted bug jobs: qj-bytes `bug` did not fail on either side (the harness `git add` normalized `f/sh.sh` to LF under
  its `eol=lf` rule). The other planted jobs fail on both sides.
- All qj slots (Windows `%TEMP%\lci-slots`, WSL `/tmp/lci-slots`), harness clones and scratch dirs were deleted at
  the end.

- Not rerun here: the git-state matrix (`fetch-depth` forms, `fetch-tags`, `ref:` forms, sparse, `filter`, `path:`,
  `clean: false`, `set-safe-directory`, upstream, shallow, tags, `describe`): earlier waves list it as matching on the
  same checkout code. Not tested: `show-progress: false`, checkout@v7, `--hosted`.

## Checked and matching

`--isolate`, both OSes (qj-bytes, v4 depth 1 and v5 depth 0): SHA-256 of the file bytes and `git ls-files --eol`
for `eol=lf` (with a committed CRLF), `eol=crlf`, `binary`, `text=auto` (LF and CRLF), `-text`, `ident` (`$Id$`),
`working-tree-encoding=UTF-16LE-BOM`, a `filter=` driver that is not configured, `text=auto eol=crlf`, a CRLF file and
a mixed-ending file with no attributes, a lone CR; `git status --porcelain`, `git diff --quiet`; `core.autocrlf`
scope (Windows `system:true` on both, Linux unset on both). qj-cred v4/v5: extraheader in `.git/config`, local
config key names (Windows `core.symlinks` only in lci: host environment, as ZC noted).

## Ruled out

- Windows --isolate stable slot: a step that writes a tracked file in place (same size) and puts back its mtime does
  not leave stale content in the next run: the reused slot gave the committed bytes (qj-slot, two local runs with
  `--isolate --no-cache`).
- Shared workspace: all git state and bytes come from the user's clone (ADR 0040).
- `git commit` in a step works in lci with the user's identity: ADR 0139 keeps the user's global config by design.
