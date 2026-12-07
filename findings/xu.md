# XU findings: repository layout and checkout edge cases (workflow discovery, checkout content, LFS)

lci 0.0.0-dev+5b2d0a9 (Windows) and 0.0.0-20261206211229-5b2d0a9df5d2 (WSL Ubuntu-26.04), commit 5b2d0a9.
Host git: Windows Git 2.55 with git-lfs 3.7.1 (global `filter.lfs.*`, `required=true`); WSL git without git-lfs.

Publisher: `findings/xu_pub.py` (as `harness/difftest.py`, plus `xu.json`: `extra` paths written with
`update-index --cacheinfo` (case twins, names that NTFS refuses), `lfs` files uploaded with `git lfs push`, `gh_timeout`).
Generators: `findings/xu_gen.py` (wave 1), `findings/xu_gen2.py` (wave 2). `xu.json` key `gitlinks`
`{"path": "sha"}` adds a submodule entry (mode 160000). Rerun lci legs of a published fixture: `python findings/xu_pub.py rest <fixture>`.

## Fixtures run

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xu-lfs | 6 diffs (nolfs: lci real content, GitHub pointer) | 6 diffs (withlfs: lci pointer, GitHub real content) | https://github.com/sankalphs/lci-difftest/actions/runs/47759579549 |
| xu-lfs-iso | 6 diffs (same as xu-lfs) | 6 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47759603618 |
| xu-min-lfs | 4 diffs (finding 1) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47760193783 |
| xu-min-lfs-iso | 4 diffs (finding 1) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47760215309 |
| xu-disc-link | exit 2 (#49 only) | link.yml only in lci (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47759616643 |
| xu-min-wflink | exit 2 (#49 only) | link.yml only in lci (finding 2) | https://github.com/sankalphs/lci-difftest/actions/runs/47760133990 |
| xu-disc-case | 2 workflows only in lci (finding 3) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759620730 |
| xu-min-wfcase | 1 workflow only in lci (finding 3) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47760139553 |
| xu-disc-bad | exit 2: empty/comment-only/non-mapping files stop the run (#49) | same (#49) | https://github.com/sankalphs/lci-difftest/actions/runs/47759625987 |
| xu-disc-many | MATCH (60 files) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759633457 |
| xu-names-bad | not run (NTFS cannot hold the names; GitHub windows also fails) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759639331 |
| xu-names-case | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759644449 |
| xu-names-case-iso | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759650370 |
| xu-co-misc | 2 diffs (dry-run push, ruled out) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759694695 |
| xu-co-misc-iso | 2 diffs (dry-run push, ruled out) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47759699836 |
| xu-disc-names | MATCH (ok, .hidden, "sp ace", non-ASCII run; sub/, UP.YML, mixed.Yaml, a.yml.bak, noext do not) | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/47770022025 |
| xu-co-opts | sparse, sparse_nocone, twice, sub, tree: shared-tree design (see Ruled out) | sparse, sparse_nocone, twice, sub: design | https://github.com/sankalphs/lci-difftest/actions/runs/47770029975 |
| xu-co-opts-iso | tree: symlink markers only (environment) | MATCH (sparse, no-cone, two checkouts, clean: false, submodules, exec bit, symlinks, export-ignore) | https://github.com/sankalphs/lci-difftest/actions/runs/47770038427 |

## Ruled out

- xu-co-misc(-iso), Windows: `git push --dry-run` with `persist-credentials: false` passes in lci (host Git Credential
  Manager supplies the credentials) and fails on GitHub (exit 128). Host credentials: environment/design (ADR 0040).
  The .gitattributes checks (working-tree-encoding UTF-16LE-BOM, ident, eol=crlf), `git status` and the extraheader
  count all match on both hosts, shared and --isolate.
- xu-disc-bad: empty, comment-only, scalar and list workflow files: lci refuses the whole run (exit 2); GitHub fails
  only those files' runs. Already #49.
- xu-lfs, Linux: `lfs: true` on the WSL host (no git-lfs) gives the pointer and the step fails (GitHub: real content,
  https://github.com/sankalphs/lci-difftest/actions/runs/47759579549). Missing tool: environment. lci reports no gap.
- xu-names-case(-iso): case twins (n/A.txt + n/a.txt, n/D/ + n/d/) collide the same way on GitHub windows-latest. MATCH.

- xu-co-opts (shared workspace, both OSes): `sparse-checkout` is not applied (note), `submodules: true` with an
  uninitialized submodule is `unsupported:checkout-submodules`, and a second `actions/checkout` in the same job neither
  cleans untracked files nor resets tracked changes that earlier steps made (GitHub: `git clean -ffdx` and
  `checkout --force`; `clean: false` still resets tracked files). Shared tree is the user's tree: design (ADR 0040).
  With `--isolate` all of them match.
- xu-co-opts(-iso), Windows: committed symlinks (`lnk -> target.txt`, `dlnk -> src`) are real links on GitHub
  windows-latest (`core.symlinks=true`) and text files in lci, shared and isolated (`core.symlinks=false`). The host
  Git for Windows system config has `core.symlinks=false`. The host CAN make symlinks (Developer Mode; `mklink` works
  without admin). Shared tree: environment. Isolated legs: the clone that lci builds takes `core.symlinks=false` from
  the host (`git init` probe, `internal/shims/fresh.go:654`), GitHub's image has `true`: candidate comment on #69
  (fresh checkout git config), not a new finding.
- Workflow file names: subdirectories, `.YML`/`.Yaml`, `.yml.bak` and no extension are ignored by both; dot, space
  and non-ASCII names run on both (xu-disc-names).
- Not run: paths longer than 260 characters. The host Git has no `core.longpaths`, so the harness clone would fail on
  Windows before lci starts (environment).

## Finding 1: --isolate checkout with `lfs: false` (the default) smudges LFS files when the host has git-lfs (false green)

- OS: windows (any host with git-lfs and the global `filter.lfs.*` config; the Git for Windows default). The WSL host
  has no git-lfs: MATCH.
- lci version: 5b2d0a9.
- Fixtures: `fixtures/xu-min-lfs-iso` (`--isolate`), `fixtures/xu-min-lfs` (shared). `data/blob.txt` is a real LFS
  object (pointer committed, object uploaded with `git lfs push`).

```yaml
on: push
jobs:
  nolfs:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4          # lfs: false is the default
      - name: show
        shell: bash
        run: echo "DIFF::head=$(head -c 24 data/blob.txt | tr -c 'a-z0-9' '_')"
      - name: test reads the real content   # planted: fails on GitHub
        shell: bash
        run: grep -q '^real lfs content' data/blob.txt
```

- Steps: `python findings/xu_pub.py all xu-min-lfs-iso` (Windows: `lci run --json --isolate --os-policy strict --no-cache`).
- Expected (GitHub): the file is the LFS pointer (`version https://git-lfs...`, 127 bytes); the planted test fails on
  both OSes. https://github.com/sankalphs/lci-difftest/actions/runs/47760215309
- Actual (lci Windows, --isolate): the file is the real content (`real lfs content for xu-...`); the test passes; the
  job is green, no note. actions/checkout sets `GIT_LFS_SKIP_SMUDGE=1` when `lfs` is false.
- Cause shown: in a fresh clone of the fixture (new isolate slot), `GIT_LFS_SKIP_SMUDGE=1 lci run --json --isolate`
  gives the pointer and exit 1 (as GitHub); without the variable, exit 0. In the reused slot of the harness work dir,
  the variable did not help; probably the reused slot kept the smudged file of the last run (not verified).
- Likely cause: `internal/shims/fresh.go:222-226` (`git checkout --force` of the isolated leg runs with the host env and
  the global smudge filter; `shimGitEnv` at `fresh.go:599` has no `GIT_LFS_SKIP_SMUDGE=1` for `lfs: false`).
- Note (shared workspace, probably design ADR 0040): `fixtures/xu-min-lfs` without --isolate also gives the smudged
  content (https://github.com/sankalphs/lci-difftest/actions/runs/47760193783). The shared tree is the user's tree;
  `internal/shims/checkout.go:90-101` gives no note for the default `lfs: false`.
- Design check: ADR 0040 (shared: `lfs` not acted on, a note for `lfs: true`); ADR 0082 (isolated: fetch "as
  actions/checkout does") does not name LFS.
- Duplicates: none (`lfs`, `checkout lfs`, `smudge`, `git-lfs` on sankalphs/lci and Sathvikar01/lci: no match).

## Finding 2: Linux: a symlinked workflow file runs (and a dangling one is dropped); GitHub fails that workflow file

- OS: linux. Windows: only the stop-all of #49 (see below).
- lci version: 5b2d0a9.
- Fixture: `fixtures/xu-min-wflink`: `.github/workflows/ok.yml` (normal) and `.github/workflows/link.yml`, a
  committed symlink (mode 120000) to `../../wf/linked.yml`, a valid workflow. `fixtures/xu-disc-link` adds a dangling
  link `.github/workflows/dangling.yml -> nothere.yml`.

```yaml
# wf/linked.yml (the target of the symlink .github/workflows/link.yml)
name: linked
on: push
jobs:
  linked:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::linked=ran"
        shell: bash
```

- Steps: `python findings/xu_pub.py all xu-min-wflink` (`lci run --json --os-policy strict --no-cache`).
- Expected (GitHub): the run of `.github/workflows/link.yml` fails at once with "This run likely failed because of a
  workflow file issue" and no jobs (https://github.com/sankalphs/lci-difftest/actions/runs/47760133990); `ok.yml` runs
  and passes (https://github.com/sankalphs/lci-difftest/actions/runs/47760135617). A dangling link also gives a failed
  workflow-file run (https://github.com/sankalphs/lci-difftest/actions/runs/47759615501).
- Actual (lci Linux): lci follows the link and runs `linked` green (false green; a file GitHub refuses). A dangling
  link is skipped silently (GitHub: red run).
- Windows (for the record, #49 only; work clone `core.symlinks=false` in .git/config): the link is a text file `../../wf/linked.yml`; lci exits 2,
  `config.workflow_invalid: .github/workflows/link.yml:1: a workflow must be a YAML mapping with on: and jobs:`, and runs
  no workflow, `ok.yml` too (the stop-all part is #49).
- Likely cause: `internal/workflow/load.go:1685` `regularFile` accepts a symlink to a regular file (and skips a
  dangling one); the loader does not check the git mode (120000) of the file. Windows: the link is checked out as a
  text file and read as YAML. The follow is on purpose: commit eecbc30 ("skip workflow entries that are not regular
  files", fixes #614) says "A symlink to a regular file still loads." GitHub refuses it, so the intent differs from GitHub.
- Duplicates: none (`symlink` on sankalphs/lci: #274 hashFiles links, #210 exec bit; Sathvikar01/lci: #641, #529, #531,
  #526, #518, #510, none about workflow files). #49 covers only the Windows stop-all part.

## Finding 3 (low): Windows: workflows under `.github/Workflows/` (other case) run; GitHub ignores them

- OS: windows (NTFS is case-insensitive). Linux: MATCH.
- lci version: 5b2d0a9.
- Fixtures: `fixtures/xu-min-wfcase` (`.github/Workflows/wrongcase.yml` next to `.github/workflows/ok.yml`),
  `fixtures/xu-disc-case` (also `.GitHub/workflows/wrongcase2.yml`).

```yaml
# committed at .github/Workflows/wrongcase.yml (capital W)
name: wrongcase
on: push
jobs:
  wrongcase:
    strategy: { fail-fast: false, matrix: { os: [ubuntu-latest, windows-latest] } }
    runs-on: ${{ matrix.os }}
    steps:
      - run: echo "DIFF::wrongcase=ran"
        shell: bash
```

- Steps: `python findings/xu_pub.py all xu-min-wfcase`.
- Expected (GitHub): only `ok.yml` runs (https://github.com/sankalphs/lci-difftest/actions/runs/47760139553); the
  path `.github/Workflows/` is not a workflow directory.
- Actual (lci Windows): `wrongcase.yml/wrongcase` also runs (the Windows checkout merges `.github/Workflows/` and
  `.github/workflows/` into one directory). With `.GitHub/workflows/` the same. A red job in such a file gives a
  false red; a file there that GitHub never runs is tested and gated.
- Likely cause: `internal/workflow/load.go:61` `Load` lists `.github/workflows` with `os.ReadDir`; it does not check the
  case of the tracked paths (for example with `git ls-files .github/workflows`).
- Duplicates: none (`Workflows case`, `workflow directory case`).
