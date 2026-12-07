# yr: remote action resolution and loading (`uses: owner/repo[/path]@ref`, `remote_actions: true`)

lci: Windows `lci 0.0.0-dev+5b2d0a9` (5b2d0a9df5d2, windows/amd64); WSL `lci 0.0.0-20261206211229-5b2d0a9df5d2` (linux/amd64).

Action library (no workflow files; built and pushed by `findings/yr_pub.py`, SHAs in `findings/yr_refs.json`):

| ref | commit | content |
|---|---|---|
| branch `fx/yr-lib`, tags `yr-lt` (light), `yr-at` (annotated), `yr-at2` (tag of tag), `yr-pkg@1.0` (light) | A 5aad28ed | `info/` (composite, prints VERSION, `github.action_*`, `GITHUB_ACTION_*`, files), root `action.yml`, `both/` (yml+yaml), `dockpre/` (yml+Dockerfile), `bom/` (BOM+CRLF), `nodesub/` (node24, `dist/index.js`, post, committed `node_modules`), `nodeup/` (`main: ../shared/main.js`), `nested/`, `nestbad/`, `lower/`, `symdir` -> `info`, `symf/link.txt` -> `../VERSION` |
| tag `yr-dup` / branch `yr-dup` | B 8d1e5a6a / C 26e8fb03 | same name, VERSION `dup-tag` / `dup-branch` |
| (branch `fx/yr-del`, deleted at once) | D 7f8d555d | VERSION `deleted` |
| `fx/yr-lib2` | E 6667cd9a | `exp/` with `export-ignore` / `export-subst` attributes |
| `fx/yr-lib3` | F b39a7307 | `lfs/real.bin` stored in Git LFS (object uploaded) |
| `fx/yr-lib4` | G 6d27889a | `nestiff/` (inner bad ref under `if: false`), `nestgit/` (inner `repo.git`) |

Consumers: `fixtures/yr-use` (5 workflow files), `yr-refs` (one file per ref case), `yr-nest`, `yr-min-*`. All have `.lci.yml`
`remote_actions: true` and `difftest.json` `lci_args: ["--parallel", "1"]`. Generator: `findings/yr_gen.py`. Compact compare:
`python findings/yr_cmp.py <fixture>`.

---

## 1. `uses: owner/repo.git[/path]@ref` runs in lci; GitHub fails the job: "repository not found" (false green)

- Severity: medium (false green, no gap).
- OS: both. lci version: 5b2d0a9.
- Minimal workflow (`fixtures/yr-min-dotgit`, branch `fx/yr-min-dotgit`, `.lci.yml`: `remote_actions: true`):

```yaml
on: push
jobs:
  dotgit:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: a
        uses: sankalphs/lci-difftest.git/info@fx/yr-lib
        with:
          tag: dotgit
      - if: always()
        shell: bash
        run: echo "DIFF::dotgit.outcome=${{ steps.a.outcome }}"
  plain: ...   # echo "DIFF::plain=ok"
```

- Steps: `python harness/difftest.py all yr-min-dotgit`; or `git clone -b fx/yr-min-dotgit https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`.
- Expected (GitHub): the job fails in "Set up job": `##[error]Unable to resolve action sankalphs/lci-difftest.git, repository not found`.
  https://github.com/sankalphs/lci-difftest/actions/runs/47849134146/job/146732828055 (ubuntu),
  https://github.com/sankalphs/lci-difftest/actions/runs/47849134146/job/146732828848 (windows).
- Actual (lci, Windows and WSL): the action runs (`dotgit.version=lib`, outcome `success`), the job is `success`, no gap,
  `lci run` exit 0, `ok: true`. So `lci push` posts a green status for a commit whose job always fails on GitHub.
- Also inside a remote composite action (`yr-nest` job `n_git`: `nestgit/action.yml` uses `sankalphs/lci-difftest.git/info@fx/yr-lib`):
  GitHub fails "Set up job" (https://github.com/sankalphs/lci-difftest/actions/runs/47849122720/job/146732787014); lci runs it green.
  First seen in `yr-use` `m_dotgit` (run 47848232672).
- Likely cause: `internal/remote/remote.go:94` `nameRE` (`^[A-Za-z0-9_.-]+$`) takes `lci-difftest.git` as a repository name,
  and `url()` (`remote.go:220-226`) builds `https://github.com/sankalphs/lci-difftest.git`, which git serves. GitHub resolves the
  name through its API, where `lci-difftest.git` is no repository. Fix idea: refuse a repo name that ends in `.git`
  (as not found), or resolve the name exactly as GitHub does.
- Duplicates: none. Searched sankalphs/lci and Sathvikar01/lci: ".git suffix", ".git repository name", "repository not found", "remote action".
  Nearest: #150 (if: false), #206 (reusable workflows refused at startup).

## 2. A ref with `@` (`uses: owner/repo/path@yr-pkg@1.0`): GitHub refuses the workflow file at startup; lci runs it green

- Severity: medium (false green, no gap, when the ref exists).
- OS: both. lci version: 5b2d0a9.
- Minimal workflow (`fixtures/yr-min-pkgat`; needs the tag `yr-pkg@1.0` (KEPT) for lci):

```yaml
on: push
jobs:
  pkgat:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - id: a
        uses: sankalphs/lci-difftest/info@yr-pkg@1.0
        with:
          tag: pkgat
      - if: always()
        shell: bash
        run: echo "DIFF::pkgat.outcome=${{ steps.a.outcome }}"
  plain: ...   # echo "DIFF::plain=ok"
```

- Steps: `python harness/difftest.py all yr-min-pkgat`.
- Expected (GitHub): the run fails at startup with no jobs ("This run likely failed because of a workflow file issue"), also the
  `plain` job does not run: https://github.com/sankalphs/lci-difftest/actions/runs/47849764266 (no jobs).
  With a ref that does not exist (`@yr-nope@1.0`, `fixtures/yr-min-pkgat2`) GitHub refuses the file the same way
  (https://github.com/sankalphs/lci-difftest/actions/runs/47850686854, no jobs),
  so it is a parse/validation refusal, not a resolution failure. lci then lists `skip:remote-action-unavailable` (gap) and
  runs `plain` green.
  Same in `yr-refs` file `t_pkgat.yml`: https://github.com/sankalphs/lci-difftest/actions/runs/47849113513 and in `yr-use`
  `refs.yml` (the whole 12-job file refused): https://github.com/sankalphs/lci-difftest/actions/runs/47848228199.
  Control: the same file with `@yr-lt` (same commit) runs (`yr-refs` `t_lt.yml`, run 47849116859). The API and the logged-out
  run page do not show the error text.
- Actual (lci, Windows and WSL): the ref resolves (tag `yr-pkg@1.0` -> 5aad28ed), the action runs; jobs `pkgat` and `plain`
  `success` on both hosts, `gaps: []`, exit 0, `ok: true`.
- Likely cause: `internal/remote/remote.go:108` `Parse` cuts at the FIRST `@` and takes the rest (`yr-pkg@1.0`) as the ref.
  GitHub's workflow parser refuses a `uses:` with more than one `@`. lci should refuse the file (config.workflow_invalid) or
  at least list a gap.
- Duplicates: none. Searched sankalphs/lci and Sathvikar01/lci: "uses @ ref", "two @", "workflow file issue". Related: #206 (remote reusable call refused at
  startup is only a gap), #318 (malformed local reusable `uses:`), #162 (validation gaps).

## 3. Remote action files are a `git checkout`, not GitHub's archive: `export-ignore` / `export-subst` ignored, LFS files smudged

- Severity: medium (an action runs with other files than on GitHub; silent).
- OS: both (export attributes); LFS: any host whose git has the `git-lfs` filter (Windows here; WSL has no git-lfs).
- lci version: 5b2d0a9.
- GitHub downloads an archive of the commit (tarball / zipball), made by `git archive` rules: files with `export-ignore` are
  absent, `export-subst` files have `$Format:...$` expanded, LFS files are their pointer text (the repository setting
  "Include Git LFS objects in archives" is off by default).
- Minimal workflows (`fixtures/yr-min-export`, `fixtures/yr-min-lfs`):

```yaml
# yr-min-export: uses: sankalphs/lci-difftest/exp@fx/yr-lib2
#   .gitattributes of fx/yr-lib2: exp/ign.txt export-ignore / exp/igndir export-ignore / exp/subst.txt export-subst
#   exp/subst.txt = "author=$Format:%an$"; exp/action.yml (composite):
#     echo "DIFF::exp.files=$(cd "$GITHUB_ACTION_PATH" && ls -A | tr '\n' ',')"
#     echo "DIFF::exp.subst=$(cat "$GITHUB_ACTION_PATH/subst.txt")"
# yr-min-lfs: uses: sankalphs/lci-difftest/lfs@fx/yr-lib3
#   lfs/real.bin is an LFS file (content "yr real lfs content\n", 20 bytes; the object is on GitHub's LFS store)
#     echo "DIFF::lfs.head=$(head -c 7 "$GITHUB_ACTION_PATH/real.bin")"
#     echo "DIFF::lfs.size=$(wc -c < "$GITHUB_ACTION_PATH/real.bin" | tr -d ' ')"
```

- Steps: `python harness/difftest.py all yr-min-export yr-min-lfs`.
- Expected (GitHub): `exp.files=action.yml,subst.txt,`, `exp.subst=author=difftest`
  (https://github.com/sankalphs/lci-difftest/actions/runs/47849145191/job/146732866851 ubuntu, .../job/146732867480 windows);
  `lfs.head=version`, `lfs.size=127` (pointer; https://github.com/sankalphs/lci-difftest/actions/runs/47849155218/job/146732904152 windows).
- Actual (lci): `exp.files=action.yml,ign.txt,igndir,subst.txt,`, `exp.subst=author=$Format:%an$` (Windows and WSL);
  `lfs.head=yr real`, `lfs.size=20` on Windows (the host's global `filter.lfs.*` smudges the file during `git checkout`;
  `filter.lfs.required=true`, so a missing LFS object would likely fail the whole fetch and give a gap: expected, not tested). WSL (no git-lfs) matches GitHub.
- Also (low): a file symlink in the action repo (`symf/link.txt` -> `../VERSION`) is a regular file holding `lib` on GitHub
  ubuntu (`[ -L ]` false; https://github.com/sankalphs/lci-difftest/actions/runs/47848232672/job/146729674907) and a symlink in
  lci WSL (`symf.islink`: GitHub `no`, lci `yes`). Windows matches (text file `../VERSION` on both). A directory symlink
  (`symdir` -> `info`) runs on both on Linux; on Windows GitHub fails "Can't find 'action.yml'…" and lci lists a gap (matched).
- Impact: an action whose repository relies on `export-ignore` (to hide test data, big fixtures, or files that conflict),
  on `export-subst` (version stamps), or that ships LFS pointers, sees other files in lci. Windows actions get LFS content that
  GitHub never downloads.
- Likely cause: `internal/remote/remote.go:447-485` `download` (`git init` + `git fetch --depth 1` + `git checkout`), which
  runs with the host git config. Same function as #148 (CRLF from host `core.autocrlf`). Fix idea: extract
  `git archive <sha>` (applies export-ignore/export-subst, keeps LFS pointers, no autocrlf), or at least
  `-c filter.lfs.smudge= -c filter.lfs.process= -c filter.lfs.required=false`.
- Duplicates: none for export attributes or LFS in remote actions. Searched sankalphs/lci and Sathvikar01/lci: "export-ignore",
  "export-subst", "git archive", "lfs action", "tarball", "symlink action". Related: #148 (same `download`, CRLF + marker; could be merged there as "copy differs from GitHub's
  archive"), #287 (--isolate checkout smudges LFS, different code path).

## 4. (low) `uses:` forms GitHub runs are skipped as gaps: blanks around the value, `owner/repo/@ref`, `owner/repo//path@ref`

- OS: both. lci version: 5b2d0a9.
- Minimal workflow (`fixtures/yr-min-spaces`, three files; same step shape as finding 1):

```yaml
uses: "sankalphs/lci-difftest/info@fx/yr-lib "   # trail.yml (leading blank: yr-use space.yml s_lead, same result)
uses: sankalphs/lci-difftest/@fx/yr-lib          # empty.yml: root action
uses: sankalphs/lci-difftest//info@fx/yr-lib     # dslash.yml
```

- Steps: `python harness/difftest.py all yr-min-spaces`.
- Expected (GitHub): all run the action (`version=lib`, root `root.version=lib`), outcome `success`. The trailing blank is
  trimmed (step title `Run sankalphs/lci-difftest/info@fx/yr-lib`); the empty path is the repository root; `//info` is `info`.
  https://github.com/sankalphs/lci-difftest/actions/runs/47849167752/job/146732947731 (trail),
  https://github.com/sankalphs/lci-difftest/actions/runs/47849167874/job/146732948103 (empty),
  https://github.com/sankalphs/lci-difftest/actions/runs/47849168035/job/146732950542 (dslash); windows legs the same.
- Actual (lci, Windows and WSL): step `skipped`, `skip:remote-action-unavailable`, note
  `<uses>: not owner/repo[/path]@ref`; a gap. Fails closed (gap blocks `lci push`), but the user must change a file GitHub
  accepts. The leading-blank form also gets a gap id with a leading blank (`action: sankalphs/lci-difftest/info`).
- Likely cause: `internal/remote/remote.go:104-125` `Parse`: refuses blanks in the ref (line 109) instead of trimming the
  value, and maps the path `""` / `"/info"` (lines 117-121) to "not a remote action".
- Duplicates: #318 notes "a leading blank: GitHub runs it, lci skips" for LOCAL reusable workflow calls (different code path).
  None for remote actions. Searched sankalphs/lci and Sathvikar01/lci: "trailing space uses", "trim uses",
  "remote-action-unavailable". Related only: #332 (blanks around working-directory).

## 5. A remote action repository that is gone (deleted; private is expected the same, not tested) still runs green from lci's saved ref: the server's "not found" counts as offline

- Severity: medium (false green, no gap, after one earlier run on the host). OS: both (code path is shared; tested on Windows).
- lci version: 5b2d0a9.
- GitHub: an action whose repository does not exist fails the job in "Set up job": `Unable to resolve action
  sankalphs/lci-difftest.git, repository not found` (finding 1, https://github.com/sankalphs/lci-difftest/actions/runs/47849134146/job/146732828055);
  ZD's `zd-err` (`Unable to resolve action sankalphs/zd-no-such-repo, repository not found`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/47706162842).
- Hand test (no GitHub counterpart possible: the brief allows no repository creation or deletion). Script
  `C:\Users\sanka\AppData\Local\Temp\...\scratchpad\delrepo.sh` (copy below): a bare repo `srv/own/act` with tag `v1`
  (composite action), `LCI_ACTIONS_URL=file:///<srv>`, a scratch `LCI_ACTIONS_DIR`, workflow `uses: own/act@v1`,
  `.lci.yml` `remote_actions: true`.
  1. `lci run --json --os-policy all --no-cache` -> action runs, `remote: cached false`.
  2. `rm -rf srv/own/act` (the repository is gone).
  3. Same command -> job `success`, `remote: [{owner: own, repo: act, ref: v1, sha: 5389…, cached: true, offline: true}]`,
     `gaps` only `run:os-substituted`, `ok: true`.
- Expected: the step fails or at least is a gap (`skip:remote-action-unavailable`), as on a cold cache, because the server
  answered: the repository does not exist.
- With github.com the same path is taken: ZD's notes (`findings/zd.md` F3) show `git ls-remote` of a missing repository exits
  128 with `remote: Repository not found.` (Windows, credential manager) or `could not read Username … terminal prompts
  disabled` (WSL, no credentials). Both are not `notFoundError`, so `fetch` uses the saved commit with `offline: true`.
- Likely cause: `internal/remote/remote.go:242-253` `fetch`: every `resolve` error other than `notFoundError` (a missing
  tag/branch in a good `ls-remote` answer) falls back to the saved ref file. `git ls-remote` failing with "Repository not found"
  (or an auth prompt, which is how GitHub answers for a private/missing repo without credentials) is an answer, not an
  unreachable server. Same in `verify` (`remote.go:345-385`) for shims (ADR 0116). Fix idea: treat exit 128 with
  "not found"/"could not read Username" text as not found, or only fall back on network errors.
- Duplicates: none. Searched sankalphs/lci and Sathvikar01/lci: "offline", "offline saved commit", "remote action offline",
  "deleted repository action", "ref not verified". Related: Sathvikar01/lci#644 (offline ref cache from another server),
  Sathvikar01/lci#822 (offline long ref), both different. ZD noted this as a note only (not filed).

```bash
# delrepo.sh core (Git Bash on Windows)
git init src && (cd src && <add action.yml> && git commit -m a && git tag v1)
git clone --bare src srv/own/act
export LCI_ACTIONS_URL="file:///$(cygpath -m srv)" LCI_ACTIONS_DIR="$PWD/cache"
(cd use && lci run --json --os-policy all --no-cache)   # runs, cached false
rm -rf srv/own/act
(cd use && lci run --json --os-policy all --no-cache)   # runs green, offline true
```

---

## Comment candidates

- **#150** (unresolvable action ref under `if: false`: no gap): also inside a remote composite action. `nestiff/action.yml`
  has `- if: false` + `uses: sankalphs/lci-difftest/info@yr-no-such-ref`. GitHub fails "Set up job" (it resolves the composite's
  nested actions there): https://github.com/sankalphs/lci-difftest/actions/runs/47849122720/job/146732787202 (ubuntu),
  .../job/146732786877 (windows). lci: the composite runs, job `success`, NO gap (`out/yr-nest/*.json` gaps empty),
  `ok: true`. Fixture `yr-nest` job `n_iff` (library `fx/yr-lib4`).
- **#63** (`GITHUB_ACTION_PATH` cleaned): also for remote actions with `..` in the path. `uses: sankalphs/lci-difftest/x/../info@fx/yr-lib`
  (and `x\..\info`): GitHub Linux finds the action but keeps `GITHUB_ACTION_PATH=/home/runner/work/_actions/sankalphs/lci-difftest/fx/yr-lib/x/../info`,
  so `cat "$GITHUB_ACTION_PATH/../VERSION"` fails (`x` does not exist) and the step fails
  (https://github.com/sankalphs/lci-difftest/actions/runs/47848232586/job/146729674409, bslash: .../job/146729674191). GitHub
  Windows passes. lci (both OSes) cleans the path to `.../info`: the step passes (false green on Linux). `yr-use` `paths.yml`
  `p_dotdot`, `p_bslash`.
- **ADR 0093 design question (gap with `ok: true` where GitHub fails "Set up job")**, new cases beside ZD's (#150 notes):
  ref in another letter case (`@FX/YR-LIB`, `@YR-LT`: GitHub `unable to find version`; lci `no tag or branch of that name`,
  `yr-refs` runs 47849116822, 47849116851); subdirectory in another letter case on Linux (`LOWER` for `lower/`: GitHub
  `Can't find 'action.yml'…`, lci WSL `unsupported:remote-action-missing`; on Windows both run); a nested unresolvable ref in an
  active composite step (`nestbad`, run 47848232672 job m_nestbad: GitHub fails Set up job, lci runs the steps before and after
  and lists a gap); a directory symlink action on Windows. The gap id is per action (`action:sankalphs/lci-difftest/info`), so
  an `accept_skips` entry for a good use of the action also hides a bad ref of it.
- **#318 / #162** (malformed `uses:` only a gap): `uses: sankalphs/lci-difftest/info` (no `@`): GitHub refuses the file at
  startup (https://github.com/sankalphs/lci-difftest/actions/runs/47848230603, `yr-use` `noat.yml`); lci lists
  `unsupported:invalid-step`, exit 0, `ok: true`.

## Checked and matching (GitHub = lci Windows and WSL)

- Refs: branch with `/` (`fx/yr-lib`), lightweight tag, annotated tag, tag of an annotated tag (`yr-at2`, peeled), full SHA,
  root action `owner/repo@ref`. Same name tag and branch on different commits (`yr-dup`): the TAG wins on both
  (`version=dup-tag`). The SHA of a commit whose only branch was deleted (D): GitHub and lci both fetch and run it.
- Metadata: `action.yml` + `action.yaml` in one directory: `action.yml` wins on both. `action.yml` + `Dockerfile`: `action.yml`
  wins. `action.yml` with a UTF-8 BOM and CRLF line ends: runs, no stray CR in the script (`bom.len=3`).
- Node: `runs.main: dist/index.js` + `post: dist/post.js`, committed `node_modules` (require works), `GITHUB_STATE` into post,
  outputs, inputs, `GITHUB_ACTION_REPOSITORY`/`GITHUB_ACTION_REF` in the node process, cwd = workspace. `runs.main:
  ../shared/main.js` (outside the action dir, inside the repo) runs on both.
- Composite: outputs, `github.action_repository` / `github.action_ref` (empty in composite `run:` steps on both),
  `GITHUB_ACTION_REPOSITORY` / `GITHUB_ACTION_REF` (empty on both inside the composite's run steps), `github.action_path`
  = `GITHUB_ACTION_PATH`, last path segment. A remote composite that uses another remote action (tag ref) and a `./` action
  (resolved against the consumer workspace on both).
- Paths `./info`, `info/`: run on both.
- Linux: directory symlink action runs on both.

## Ruled out

- `docker://alpine:3.20`: `lci plan` on the Windows host gives `unsupported:docker-action` (a gap; ADR 0002, Docker Desktop
  not running). Windows legs: #179. A Dockerfile-only or `using: docker` remote action was NOT run; by code read
  (`internal/planner/steps.go:202`) it is `unsupported:docker-action` without Docker.
- Short SHA, missing ref, missing repository, unknown 40-hex SHA, `refs/...` refs, `if: false`: covered by ZD (#149, #150).
  A missing OWNER was not run by ZD or here (same `git ls-remote` path as a missing repository).
- A deleted TAG (repository still there) with a warm lci cache: `resolve` returns `notFoundError` (server answered) before the saved commit is read
  (`remote.go:242-246`), so lci does not run the old commit. The saved commit is used only when the server cannot be reached
  (ADR 0093 `offline`). Code read only.
- Windows CRLF in action files: #148 (avoided here with `* -text` in the library).

## Fixtures

| fixture | windows | linux |
|---|---|---|
| yr-use (5 files) | diffs: F1 (m_dotgit), F2 (refs.yml refused on GitHub), F3 (exp, lfs), F4 (s_trail, s_lead, p_empty, p_dslash); comments (#63 no diff on Windows; nestbad, symdir gap) | diffs: F1, F2, F3 (exp, symf), F4; #63 (p_dotdot, p_bslash); comments (nestbad, LOWER gap) |
| yr-refs (12 files) | F2 (t_pkgat); refcase/tagcase gap (design); rest MATCH | same |
| yr-nest | F1 (n_git), #150 comment (n_iff) | same |
| yr-min-dotgit | F1 | F1 |
| yr-min-pkgat | F2 | F2 |
| yr-min-pkgat2 (ref does not exist) | F2 (GitHub still refuses; lci gap) | same |
| yr-min-export | F3 | F3 |
| yr-min-lfs | F3 | MATCH (no git-lfs in WSL) |
| yr-min-spaces | F4 | F4 |

Logs: `findings/out_yr_1.log` (yr-use), `out_yr_2.log` (yr-refs, yr-nest, mins; the gh step of yr-min-dotgit hit an API error),
`out_yr_3.log` (gh retry + compare), `out_yr_4.log` (yr-min-pkgat), `out_yr_5.log` (yr-min-pkgat2).

## Cleanup

- Deleted: tags `yr-lt`, `yr-at`, `yr-at2`, `yr-dup`; branches `yr-dup`, `fx/yr-del`.
- KEPT: tag `yr-pkg@1.0` (lci needs it to reproduce finding 2; GitHub refuses the file without it too).
- Branches left (fixture/library branches, as for other children): `fx/yr-lib`, `fx/yr-lib2`, `fx/yr-lib3`, `fx/yr-lib4`,
  `fx/yr-use`, `fx/yr-refs`, `fx/yr-nest`, `fx/yr-min-{dotgit,export,lfs,pkgat,spaces}`.
- Rerun note: `yr-use` and `yr-refs` refer to the deleted tags (`nested/` uses `info@yr-lt`): rerun `python findings/yr_pub.py publish`
  first (fixed dates, so the SHAs are the same), then `python findings/yr_pub.py delete` (keeps `yr-pkg@1.0`; `--all` deletes it).
  Rerun a consumer under a NEW fixture name (BRIEF: GitHub starts no run for an orphan force-push of the same branch).
- lci caches on both hosts now hold `sankalphs/lci-difftest` commits A, D, E, F, G (Windows F has the smudged LFS file), and
  `sankalphs/lci-difftest.git` (A) from finding 1 (`%LOCALAPPDATA%/lci/actions/sankalphs/lci-difftest.git`,
  `~/.cache/lci/actions/sankalphs/lci-difftest.git`).
- GitHub LFS store of sankalphs/lci-difftest: one 20-byte object (`lfs/real.bin`, oid e3b26716aa…) from `fx/yr-lib3`. Deleting
  the branch does not delete LFS objects (only deleting the repository or GitHub support does).
