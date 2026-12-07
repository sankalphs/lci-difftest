# YH findings: actions/checkout options and the git state that steps see

lci `0.0.0-dev+5b2d0a9` (Windows, `lci version`); WSL Ubuntu-26.04 lci of the same commit 5b2d0a9 (per BRIEF; not re-checked).
Shared legs are the harness default; `-iso` fixtures run `lci run --isolate`.
Multi-commit fixtures (3 commits, annotated tag on the root, lightweight tag on HEAD~1) use
`harness/u_pub.py` plan `git`; `findings/yh_pub.py` also tags the head commit (`<name>-head`, `<name>-ahead`).
Marker diff helper: `python findings/yh_cmp.py <fixture> <windows|linux> [job]`.
Windows legs need `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=http.postBuffer GIT_CONFIG_VALUE_0=1048576` on this host
(the global 1 GB `http.postBuffer` makes `git clone` run out of memory).

## 1. actions/checkout `ref:` passes for a short SHA and for git revision expressions (HEAD, @, <sha>^{commit}, <branch>~0); GitHub fails the step (false green)

- OS: both (Windows and Linux), shared and `--isolate` legs.
- Severity: medium (a workflow whose checkout fails on GitHub is green in lci).

Minimal workflow (`fixtures/yh-min-ref`, branch `fx/yh-min-ref`; `yh-min-ref-iso` = same with `--isolate`):

```yaml
on: push
jobs:
  ref:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - uses: actions/checkout@v4
      - id: s
        run: echo "short=${GITHUB_SHA:0:7}" >> "$GITHUB_OUTPUT"
      - {id: short, continue-on-error: true, uses: actions/checkout@v4, with: {ref: "${{ steps.s.outputs.short }}"}}
      - {id: head,  continue-on-error: true, uses: actions/checkout@v4, with: {ref: HEAD}}
      - {id: peel,  continue-on-error: true, uses: actions/checkout@v4, with: {ref: "${{ github.sha }}^{commit}"}}
      - if: always()
        run: echo "DIFF::short=${{ steps.short.outcome }} head=${{ steps.head.outcome }} peel=${{ steps.peel.outcome }}"
```

Steps to reproduce: `git clone -b fx/yh-min-ref https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`
(or `python harness/difftest.py all yh-min-ref yh-min-ref-iso`).

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47822527148 and https://github.com/sankalphs/lci-difftest/actions/runs/47824158070 (yh-min-ref; `--isolate`: yh-min-ref-iso, https://github.com/sankalphs/lci-difftest/actions/runs/47824165282)):
each of these checkouts fails. actions/checkout treats only a 40-hex (or 64-hex) value as a commit; anything else is a
branch or tag name and goes into a refspec:
- short SHA (7 and 12 chars): `git fetch ... origin +refs/heads/81c0c90*:refs/remotes/origin/81c0c90* +refs/tags/81c0c90*:refs/tags/81c0c90*` exits 1, step fails after 3 tries;
- `HEAD`, `@`: same (`+refs/heads/HEAD*:...`), step fails;
- `<sha>^{commit}`, `<branch>~0`: `fatal: invalid refspec '+refs/heads/<sha>^{commit}*:refs/remotes/origin/<sha>^{commit}*'`, exit 128.

Actual (lci): every one of these steps is `success` and is not in `result.skipped` or `gaps`, on both hosts and in
`--isolate` legs (exception: `--isolate` `<branch>~0` fails, as on GitHub). Shared: `sameRef` accepts a 7+ char SHA
prefix, then `git rev-parse <ref>^{commit}` resolves any revision expression to the tested commit. Isolated: the same
`sameRef`/`rev-parse` path; a short SHA checks out a detached HEAD.

| ref | GitHub | lci shared | lci --isolate |
|---|---|---|---|
| first 7 / 12 chars of github.sha | failure | success | success |
| `HEAD`, `@` | failure | success | success |
| `${{ github.sha }}^{commit}` | failure | success | success |
| `${{ github.ref_name }}~0` | failure | success | failure |

Note for filing: both accepted forms are explicit ADR 0040 item 4 decisions ("the SHA or a prefix of 7 or more
characters" and "a ref that `git rev-parse <ref>^{commit}` resolves to the SHA"), so this is a request to change that
design: GitHub refuses both.

Likely cause: `internal/shims/checkout.go` `sameRef` (prefix rule, line ~255) and the `revParse(ctx, ..., ref+"^{commit}")`
fallback in `checkout` (line ~73-77) and `checkoutFresh` (line ~163-166). ADR 0040 lists "a prefix of 7 or more characters"
and "a ref that `git rev-parse <ref>^{commit}` resolves to the SHA" as accepted names, but actions/checkout accepts neither.
A ref that is not a full SHA should be looked up only as `refs/heads/<ref>`, `refs/tags/<ref>` or a full `refs/...` name.

Duplicate check: `gh issue list --search "short SHA checkout" / "checkout HEAD ref" / "rev-parse ref checkout"` on
sankalphs/lci: none. Sathvikar01/lci #519 (closed) is about short SHA attaching HEAD to a branch in `--isolate` and
assumes GitHub accepts a short SHA; the GitHub run above shows it does not. New finding.

## 2. Windows: checkout `ref:` with the branch name in another letter case passes (NTFS ref files); GitHub fails

- OS: Windows only (shared and `--isolate`). Linux lci gives `unsupported:checkout-ref` (shared) or fails (isolate).
- Severity: low/medium (false green).

Minimal workflow: `fixtures/yh-min-ref` step `ubranch`:

```yaml
      - id: s
        run: echo "ubranch=$(echo "$GITHUB_REF_NAME" | tr a-z A-Z)" >> "$GITHUB_OUTPUT"
      - {id: ubranch, continue-on-error: true, uses: actions/checkout@v4, with: {ref: "${{ steps.s.outputs.ubranch }}"}}
```

Steps to reproduce: as finding 1 (`fx/yh-min-ref`, `fx/yh-min-ref-iso` with `--isolate`), on a Windows host.

Expected (GitHub, runs 47822527148, https://github.com/sankalphs/lci-difftest/actions/runs/47824158070 and
https://github.com/sankalphs/lci-difftest/actions/runs/47824165282, both OSes):
`fatal: couldn't find remote ref refs/heads/FX/YH-REF`, step fails.
Same for `ref: refs/heads/FX/YH-REF`.

Actual (lci Windows, shared and isolated): `success`. The loose ref file `.git/refs/heads/fx/yh-ref` is found as
`refs/heads/FX/YH-REF` on a case-insensitive file system, so `git rev-parse refs/heads/FX/YH-REF^{commit}` gives the
tested SHA. In WSL (case-sensitive) the shared leg reports `unsupported:checkout-ref` and the isolated leg fails.
This holds only while the branch ref is a loose file (as after `git checkout -B`); a packed ref is not found in
another case.

Likely cause: same `rev-parse` fallback as finding 1 (`internal/shims/checkout.go` ~73, `checkoutFresh` ~163). A
case-sensitive compare of the resolved ref name (`git rev-parse --symbolic-full-name`, or `git for-each-ref` exact match)
would fix it. Duplicate check: "checkout ref case", "case-insensitive ref Windows": none (#289 is workflow directory
case, a different place).

## 3. actions/checkout `token:` empty (unset secret) passes; GitHub fails "Input required and not supplied: token"

- OS: both, shared and `--isolate`.
- Severity: medium (a common pattern: `token: ${{ secrets.PAT }}` where the secret is not set, e.g. in forks or
  a new repository).

Minimal workflow: `fixtures/yh-min-ref` step `token`:

```yaml
      - {id: token, continue-on-error: true, uses: actions/checkout@v4, with: {token: "${{ secrets.YH_UNSET_PAT }}"}}
```

Steps to reproduce: as finding 1 (`fx/yh-min-ref`, `fx/yh-min-ref-iso`).

Expected (GitHub, runs 47822527148, https://github.com/sankalphs/lci-difftest/actions/runs/47824158070 and
https://github.com/sankalphs/lci-difftest/actions/runs/47824165282): `##[error]Input required and not supplied: token`,
step fails. `token: ""` gives the same error (yh-ref `tokempty`).

Actual (lci): `success`, `ok: true`, no gap; `result.shimmed[].notes` is empty for the step (result.json read).
`result.missing_secrets` lists `YH_UNSET_PAT` (a warning only); with `token: ""` nothing is reported (yh-ref run
20261207T124751Z-4693: missing_secrets names only the unset secret).

Likely cause: ADR 0040 "Credential inputs (`token`, `ssh-key`, `persist-credentials`) are ignored without a note".
actions/checkout reads `token` with `required: true` (input-helper.ts), so an empty value is an error before any fetch.
The shim could fail the step when `token` is given and empty (`c.Inputs` has the key with an empty value).
Duplicate check: "token input required", "Input required and not supplied": none. Related only: #272 (github.token empty).

## 4. (low) actions/checkout `github-server-url:` is ignored; GitHub fetches from that server

- OS: both, shared and `--isolate`.

Minimal workflow: `fixtures/yh-min-ref` step `server` (`with: {github-server-url: "https://example.invalid"}`).

Steps to reproduce: as finding 1 (`fx/yh-min-ref`, `fx/yh-min-ref-iso`).

Expected (GitHub, runs 47822527148, https://github.com/sankalphs/lci-difftest/actions/runs/47824158070 and
https://github.com/sankalphs/lci-difftest/actions/runs/47824165282): `fatal: unable to access 'https://example.invalid/sankalphs/lci-difftest/': Could not
resolve host`, step fails.
Actual (lci): `success`, `result.shimmed[].notes` empty, no gap. An isolated leg also sets `origin` to `https://github.com/<repo>` (fresh.go `server`).

Likely cause: `internal/shims/checkout.go` never reads `github-server-url`. A value that is not the run's server should be
`unsupported:checkout-other-repo` (or a note at least). Duplicate check: "server-url checkout": none
(Sathvikar01 #459/#354 are about context server_url from the origin URL).

## 5. (low) --isolate: checkout `fetch-depth` is parsed with Go ParseFloat, not JavaScript Number(): `0x2`/`0b10` give full history, `Infinity` passes

- OS: both, `--isolate` only (shared legs do not apply fetch-depth, ADR 0040).

Minimal workflow (`fixtures/yh-min-depth`, 3 commits, `--isolate`):

```yaml
      - id: co
        continue-on-error: true
        uses: actions/checkout@v4
        with: {fetch-depth: "0x2"}      # also "Infinity"; "0b10" is yh-git-iso step dbin
      - if: always()
        shell: bash
        run: |
          echo "DIFF::outcome=${{ steps.co.outcome }}"
          echo "DIFF::log=$(git log --oneline | wc -l)"
          echo "DIFF::shallow=$(git rev-parse --is-shallow-repository)"
```

Steps to reproduce: `git clone -b fx/yh-min-depth https://github.com/sankalphs/lci-difftest && cd lci-difftest &&
lci run --json --isolate --os-policy strict --no-cache` (or `python findings/yh_pub.py all yh-min-depth`).

Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47822586409 and https://github.com/sankalphs/lci-difftest/actions/runs/47824204771 (yh-min-depth, jobs `hex`, `inf`)):
`Number("0x2")` = 2 and `Number("0b10")` = 2: `--depth=2`, log 2, shallow true. `Number("Infinity")` = Infinity:
`##[error]fatal: depth Infinity is not a positive number`, the step fails.

Actual (lci `--isolate`): `0x2` and `0b10` give depth 0 (full history: log 3, shallow false, and the depth-0 fetch
with all tags: own tags GitHub none, lci all four, so `git describe --tags` works in lci and fails on GitHub);
`Infinity` gives MaxInt32 and the step passes.

Likely cause: `internal/shims/fresh.go` `fetchDepth` (line ~314): `strconv.ParseFloat` refuses `0x2`/`0b10`/`0o7` (JS
Number accepts them) and accepts `Infinity`/`inf` (then clamps). Duplicate check: "fetch-depth hex": none;
Sathvikar01 #253 (round down) is fixed and different.

## Comment candidates

- **#121** (`fetch-tags: true` on v4/v5 fetches every tag): new effect with `fetch-depth: 2` + `fetch-tags: true`
  (`--isolate`, fixture yh-git-iso step d2t and yh-min-depth `twotags`): the extra `+refs/tags/*` refspec also pulls the
  root commit through its annotated tag, so lci has the whole history (log 3, `is-shallow-repository` false); GitHub v4
  has log 2, shallow true (run 47822586409). Scripts that check the depth (or `git log` ranges) see a different history.
- **#67** (checkout `ref` output for a SHA ref): GitHub v5, v6 and v7 also give an empty `ref` output for a SHA ref
  (run 47822527148, job `outv`). A 40-hex upper-case SHA ref is a success on both; GitHub's `ref` output is not the
  upper-case input (value not printed; probably empty, as for a lower-case SHA), lci outputs the input text (yh-ref `upper40`).
- **#120**: also seen in yh-git-iso and yh-co2-iso (`fetch-depth: 0` gives one remote branch; GitHub all). No new evidence.

## Checked and matching

- Checkout outputs: `commit` = github.sha for default, branch, `refs/heads/<b>` and full-SHA refs; `ref` output =
  `refs/heads/<b>` (default) and the `ref:` text for a branch, on v4, v5, v6 and v7 (yh-ref `outv`). Only the SHA-ref
  case differs (#67).
- `ref: refs/tags/<missing>`: GitHub fails; lci shared `unsupported:checkout-ref` (gap, listed), isolated fails. OK.
- Isolated legs (yh-git-iso, yh-co2-iso), both OSes: `fetch-depth` 0/1/2/" 2 "/2.9/2e0/5/-1/abc, `fetch-tags` with depth 1
  (these ran as steps in one job after earlier checkouts, so they test a re-fetch; only `2`, `0x2`, `2`+tags and `Infinity`
  ran in a fresh job, yh-min-depth; with 3 commits depth 5 cannot be told from full history),
  `ref:` lightweight tag and `refs/tags/<annotated>` at the tested commit (detached HEAD, log, shallow, tag set,
  `git describe --tags`), `ref: <tag> + fetch-depth: 0`, `path:` sub, a/b/c (depth 0), `./x/../y` (no `x` made),
  `../<ws>/z`, `${{ github.workspace }}/abs`, `./`; `path: ..` fails on both; `repository:` in upper case with `path:`;
  a second side-by-side checkout with `ref: <sha>` (detached, no remote branches); `clean: false` keeps untracked
  files and resets tracked ones, the next default checkout cleans both; `origin` URL (no `.git`), `remote.origin.fetch`,
  `git branch -a`, no `origin/HEAD`, upstream `origin/<branch>`, `.git/FETCH_HEAD` and `.git/shallow` present.
- `set-safe-directory` (default and false): the workspace is not in the global `safe.directory` for later steps on
  GitHub nor in lci (both hosts, both modes).
- Planted bugs (`bug` jobs: floor division, VERSION 1.2.1 against tag 1.2.0) fail on both sides; all job conclusions match.

## Not run here (covered elsewhere or untested)

- `submodules`, `sparse-checkout` (cone and no-cone), `lfs`: XU (xu-co-opts-iso, xu-lfs*, #287) and ZC matched/filed; not repeated.
- `filter`: #147.
- `refs/pull/...` refs: untested (no pull request in the repository).
- `repository:` naming another repository: untested here (ADR 0040 `unsupported:checkout-other-repo`, a listed gap).
- `ssh-key`, `ssh-known-hosts`, `ssh-strict`, `ssh-user`: untested (no real keys may be used).

## Ruled out

- Shared legs (ADR 0040, the workspace is the user's clone): history depth, `.git/shallow`, tag set, `git describe`,
  remote branches, `origin/HEAD`, `.git` URL suffix, no upstream (harness: unpushed branch), no FETCH_HEAD; detached HEAD
  after `ref: <sha>`/`ref: <tag>` (lci stays on the branch); a second checkout does not reset tracked changes
  (`clean`); `path:`, other `ref:` commits and `sparse-checkout`/`submodules` are listed gaps. Design.
- `persist-credentials`: GitHub writes `http.<server>/.extraheader` (v4) or an `includeIf` file (v6); lci writes neither
  (no GITHUB_TOKEN secret given; ADR 0040/0082). Design.
- Isolated legs: `core.autocrlf`/`core.eol` set and `gc.auto` missing on Linux (#69); `core.symlinks` on Windows
  (comment already on #69); remote branches after `fetch-depth: 0` (#120); tag fetch with `fetch-tags` (#121);
  `ref:` tag at another commit is `unsupported:checkout-ref` (ADR 0086).
- Windows `git config user.name` set in lci: host global git config (environment, ADR 0032).
- Windows lci legs on this host: `git clone` out of memory with the global 1 GB `http.postBuffer` (environment; harness
  legs rerun with `GIT_CONFIG_*` = 1 MiB).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| yh-ref | 20 diffs (findings 1-4, #67, shared design) | 20 diffs (same; upper-case branch is a gap) | https://github.com/sankalphs/lci-difftest/actions/runs/47822527148 |
| yh-ref-iso (--isolate) | 15 diffs (findings 1-4, #67) | 13 diffs (findings 1, 3, 4, #67) | https://github.com/sankalphs/lci-difftest/actions/runs/47822536189 |
| yh-git (3 commits + tags) | 83 diffs (finding 5 `Infinity`; rest shared design) | 90 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47822560645 |
| yh-git-iso (--isolate) | 25 diffs (finding 5, #121 comment, #120, extraheader design) | 25 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47822586409 |
| yh-min-ref | 6 diffs (findings 1-4) | 6 diffs (findings 1, 3, 4; `ubranch` gap) | https://github.com/sankalphs/lci-difftest/actions/runs/47824158070 |
| yh-min-ref-iso (--isolate) | 6 diffs (findings 1-4) | 5 diffs (findings 1, 3, 4) | https://github.com/sankalphs/lci-difftest/actions/runs/47824165282 |
| yh-min-depth (--isolate) | 8 diffs (finding 5, #121 comment) | 8 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47824204771 |
| yh-co2 (+ head tags) | 68 diffs (shared design) | 67 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47824249875 |
| yh-co2-iso (--isolate) | 8 diffs (#69, #120, ADR 0082/0086, host user.name) | 6 diffs (same) | https://github.com/sankalphs/lci-difftest/actions/runs/47824293936 |

Cleanup: the 16 tags that plan `git` / `findings/yh_pub.py` pushed (`yh-git*`, `yh-min-depth-*`, `yh-co2*`) were deleted
after the runs. Findings 1-5 need no tags (yh-min-ref is a plain fixture; yh-min-depth `hex`/`inf` do not read tags
except for the extra tag-set evidence). Only the #121 comment (`twotags`) and the yh-co2 `tagref` job need them; the
BRIEF warns that a re-published branch can start no GitHub run, so rename the fixture to rerun those. Kept branches:
`fx/yh-*` only.
