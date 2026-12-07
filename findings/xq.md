# XQ: third-party actions that read the event payload, the GitHub API, git history or runner files

lci build: Windows `lci 0.0.0-dev+5b2d0a9`, WSL 5b2d0a9.
Already covered elsewhere (not repeated): github-script push context, paths-filter, changed-files (ZX);
pre-commit/action, golangci-lint-action (ZN); head_commit/commits/git describe (U, #118/#119/#169).

## Findings

### F1: `github.token` is empty and `result.missing_secrets` does not say so; docker/metadata-action and action-junit-report fail with no hint

- OS: both. lci 5b2d0a9.
- Known design part: ADR 0034 gives no `GITHUB_TOKEN` by default (zd.md "token gap", zx.md). The new part:
  - ADR 0034 promises `result.missing_secrets` "so an agent sees why a step got an empty value".
  - `secretRefs` (`internal/runner/secrets.go:14-91`) only collects `secrets.X` references in the workflow.
  - `github.token` (explicit, or as a remote action's input default `${{ github.token }}`) is not counted. `missing_secrets` and `gaps` are `[]`.
- Severe effect on popular actions that only read public data:
  - `docker/metadata-action@v5` and `@v6`: `::error::Bad credentials` (repoData() calls `GET /repos/{repo}` with the empty token). Outputs `tags`/`labels`/`version`/`json` are all empty, the image-tag gate after it fails.
  - `docker/metadata-action` with `context: git`: same failure (repoData() is always called).
  - `mikepenz/action-junit-report@v5` with `annotate_only: true`: `::error::❌ A token is required to execute this action`. Outputs empty, later steps skipped.
  - On GitHub, metadata-action with an explicit `github-token: ''` fails the same way (m3 in xq-meta), so the failure is only the empty token.
- Not affected: `EndBug/version-check@v2` (`diff-search: true` reads the public API without a token: matches), actionlint download script.
- Minimal workflow (`fixtures/xq-min-token`):

```yaml
on: push
jobs:
  token:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: echo "DIFF::token_set=${{ github.token != '' }}"
      - id: meta
        continue-on-error: true
        uses: docker/metadata-action@v5
        with: {images: ghcr.io/example/xq, tags: type=sha}
      - run: echo "DIFF::meta=${{ steps.meta.outcome }}|${{ steps.meta.outputs.version }}"
      - name: gate on the image tag
        run: test -n "${{ steps.meta.outputs.version }}"
```

- Steps: `.lci.yml` `remote_actions: true`; `lci run --json`.
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47753306279): metadata-action success, tags `fx-xq-meta`, `sha-3febb12`, labels with `source`/`title`/`description`/`revision`.
- Actual (lci, both hosts): metadata-action `failure` (`Bad credentials`), all outputs empty; `result.missing_secrets: []`, `result.gaps: []`. The log has no note about the token.
- Likely cause: `internal/runner/secrets.go:14` `secretRefs` does not look at `github.token` (workflow expressions) or at remote action input defaults that read it.
  - Possible fix: list `GITHUB_TOKEN` in `missing_secrets` (or a gap/note) when a job reads `github.token` or an action input defaults to it, with the hint `GITHUB_TOKEN=$(gh auth token) lci run --secret GITHUB_TOKEN` (ADR 0034).
- Verdict: enhancement / diagnosability, medium (the two actions are very common). Not a GitHub mismatch by itself.
- Duplicate check: "github.token empty", "GITHUB_TOKEN empty", "token gap", "github.token" on sankalphs/lci and Sathvikar01/lci: no match. Related: S#460 (closed, plan-time `if:` on github.token).
- Minimal run: https://github.com/sankalphs/lci-difftest/actions/runs/47754029682 (`token_set=true`, `meta=success|sha-8106c60`; lci `token_set=false`, `meta=failure|`, gate red).
- Checked in the `xq-min-token` clone (Windows): with the explicit `${{ github.token }}` read, `missing_secrets: []`, `gaps: []`.
  - `GITHUB_TOKEN=dummy lci run --json --secret GITHUB_TOKEN`: `token_set=true`, metadata-action then fails with `Bad credentials` (dummy value). So the proposed hint works; a real token was not used (task rule).

### F2: `--tag` replay payload: `base_ref` is always null (GitHub: the branch whose head is the tag), `compare` is `commit/<sha>` (GitHub: `compare/<tag>`), `commits` is `[]` for a tag on a new commit (GitHub: `[head]`)

- OS: both. lci 5b2d0a9, `lci run --json --tag <tag>` with the tag checked out (ADR 0110).
- Popular reader: `docker/metadata-action` `{{base_ref}}` (`src/meta.ts:419-421` at v5) is `payload.base_ref` without `refs/heads/` on a tag push, so `type=raw,value={{base_ref}}` gives the branch on GitHub and "" in lci (once the token gap F1 is out of the way).
- Effect: the common release gate `if: startsWith(github.event.base_ref, 'refs/heads/')` (or `github.event.base_ref == 'refs/heads/main'`, "publish only a tag on main") is skipped by lci and runs on GitHub. A tag release job is never tested locally.
- Measured GitHub rules (3 placements of the tagged commit; one push of the branch first, then a separate push of only the tag):

| tagged commit | GitHub `base_ref` | GitHub `compare` | GitHub `commits` | lci (all cases) |
|---|---|---|---|---|
| head of `fx/xq-min-tagtip` (`tip`) | `refs/heads/fx/xq-min-tagtip` | `.../compare/xq-tip-1` | `[]` | `null`, `.../commit/<sha12>`, `[]` |
| parent of the head of `fx/xq-min-tagmid` (`mid`) | null | `.../compare/xq-mid-1` | `[]` | same |
| new commit on no branch (`fresh`, xq-evt, xq-names) | null | `.../commit/<sha12>` | `[head]` (1 commit, `id == sha`) | same |
| commit known only through another tag (xq-v1.2.4) | null | `.../commit/<sha12>` | `[head]` | not run locally |

  - `head_commit`, `before` (zeros), `created: true`, `deleted`/`forced` false, `after` match in all cases.
  - ADR 0110 says "Not verified against GitHub: compare of a tag push is the commit URL": it is only right for a commit that no branch has.
- Minimal workflow (`fixtures/xq-min-tagtip`, same file in `xq-min-tagmid`):

```yaml
on:
  push:
    tags: ['xq-*']
jobs:
  show:
    strategy: {fail-fast: false, matrix: {os: [ubuntu-latest, windows-latest]}}
    runs-on: ${{ matrix.os }}
    defaults: {run: {shell: bash}}
    steps:
      - run: |
          echo "DIFF::base_ref=${{ github.event.base_ref }}"
          echo "DIFF::compare=${{ github.event.compare }}"
          echo "DIFF::n_commits=${{ github.event.commits[0] && 'some' || 'none' }}"
          echo "DIFF::commit0_is_head=${{ github.event.commits[0].id == github.sha }}"
      - name: planted red
        run: exit 6
  release:
    if: startsWith(github.event.base_ref, 'refs/heads/')
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::release=ran"
```

- Steps to reproduce (`tip`):
  ```sh
  git push origin HEAD:refs/heads/fx/xq-min-tagtip    # the branch is on GitHub at HEAD
  git tag xq-tip-1
  lci run --json --tag xq-tip-1                       # then: git push origin xq-tip-1
  ```
  Helper: `python findings/xq_tag.py <fixture> <tag> fresh|tip|mid` (+ `findings/xq_local.py`).
- Expected (GitHub):
  - tip: https://github.com/sankalphs/lci-difftest/actions/runs/47754248796 — `base_ref=refs/heads/fx/xq-min-tagtip`, `compare=.../compare/xq-tip-1`, job `release` runs.
  - mid: https://github.com/sankalphs/lci-difftest/actions/runs/47754432737 — `base_ref` empty, `compare=.../compare/xq-mid-1`.
  - fresh: https://github.com/sankalphs/lci-difftest/actions/runs/47754573751 (xq-names) and 47753610458 (xq-evt) — `commits` has the head commit.
  - xq-v1.2.5 (tag at the head of `fx/xq-evt`, github-script): https://github.com/sankalphs/lci-difftest/actions/runs/47754007442 — `base_ref=refs/heads/fx/xq-evt`, `compare=.../compare/xq-v1.2.5`, `commits_len=0`.
- Actual (lci, both hosts): `base_ref` empty, `compare=.../commit/c03bff947764` (tip) / `.../commit/9e535156ff16` (mid), `release` skipped (`skip:if-false`); fresh: `commits` empty (`n_commits`/`commit0_is_head` false, github-script `commits_len=0`).
- Likely cause: `internal/runner/event.go:94-105`: the tag branch sets `commits = []` and the commit-URL `compare`, and the payload always has `"base_ref": nil`.
  - Possible fix with local data (`origin/*` refs): `base_ref = refs/heads/<b>` when the tagged commit is the head of `origin/<b>`; `compare = <server>/<repo>/compare/<tag>` when an `origin/*` branch contains the commit; else `commits = [head]` and the commit URL. Not measured: several new commits before the tag, or a commit that is the head of two branches.
- Verdict: medium (release gates on `base_ref` are a known pattern); `compare` and `commits` low.
- Duplicate check: "base_ref tag", "tag push base_ref", "event.base_ref", "tag compare", "ADR 0110" on sankalphs/lci and Sathvikar01/lci: no match. `GITHUB_BASE_REF` unset vs empty on the tag push is #58.

## Ruled out / known

- `ilammy/msvc-dev-cmd`, `microsoft/setup-msbuild`: the Windows host has no `Microsoft Visual Studio\Installer\vswhere.exe`, no msbuild on PATH, and `Microsoft Visual Studio\2019` and `\2022` are empty (no `vcvarsall.bat`, `MSBuild.exe`, `vswhere.exe`). Environment gap, not run.

- Known by design (ADR 0032/0085, no `--hosted` token): `sender` missing and `repository` with 4 keys (GitHub 81-83) in the push, tag and dispatch payloads; github-script `actor`. `GITHUB_BASE_REF` unset: #58.
- Exit-code list diffs for failed node actions (`lci=[1, ...]`, GitHub `[]`): harness noise (i.md).
- GitHub's default step name evaluates `${{ }}` (`Run echo "DIFF::token_set=false"`); lci shows it raw: #202.
- Matched fully: `mikepenz/action-junit-report@v5` with `token: not-used` (xq-junit2: counts, `require_tests` on no files, `fail_on_failure`, annotations via o_annot_cmp), `EndBug/version-check@v2` (default, `diff-search: true` without a token, `static-checking: localIsNew`; Windows fails the same way on both), actionlint download script 1.7.7 (exe name, version, own/good/bad lint results and exit code), `tj-actions/branch-names@v9` and `rlespinasse/github-slug-action@v5` on a branch push and a tag push, checkout `fetch-depth: 0` + `git describe --tags`, `--exact-match`, `rev-parse --abbrev-ref HEAD`, `symbolic-ref`, `rev-list --count`, `git tag --points-at`, `github.event.head_commit.message`/`before`, `dorny/paths-filter@v3` on a new-commit tag push, github-script context fields (eventName, ref, sha, repo, workflow, job, created/deleted/forced/before/after/base_ref null, inputs, ref_type/ref_name/ref_protected, pusher keys) on tag and dispatch.

## Not covered

- metadata-action tag/label derivation under lci: the action cannot run without a token (F1), so its templates (`{{is_default_branch}}`, `{{base_ref}}`, `{{commit_date}}`, semver/match on a tag) were compared only through the raw payload fields.
- A tag over several new commits (GitHub `commits` list), a commit that is the head of two branches (`base_ref` choice), annotated tags.
- `out/xq-names/report.md` is the tag run now (the tag run overwrote the branch-push report); the branch-push MATCH is kept only as the run URL 47754022657 and in this table.

## Side effects (host)

- Global git config unchanged on Windows; WSL still has no `~/.gitconfig`.
- lci actions cache: docker/metadata-action v5+v6, EndBug/version-check v2, mikepenz/action-junit-report v5, tj-actions/branch-names v9, rlespinasse/github-slug-action v5 (and its inner actions), actions/github-script v7, dorny/paths-filter v3.
- The actionlint binary was written into the temp clone work tree only (removed by the fixture's cleanup step).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| xq-meta (branch push; metadata-action v5/v6, `context: git`, empty token) | diffs: token gap only (F1) | same | https://github.com/sankalphs/lci-difftest/actions/runs/47753306279 |
| xq-misc (EndBug/version-check x3, action-junit-report x3, actionlint script) | version-check + actionlint MATCH; junit-report: token gap (F1); exit-code lists noise | same | https://github.com/sankalphs/lci-difftest/actions/runs/47753312741 |
| xq-evt tag push `xq-v1.2.3` (fresh; metadata-action, github-script context, paths-filter) | F1 token gap, F2 `commits`, known synthetic payload (`sender`, repository 4 keys: ADR 0032/0085); paths-filter and all other context fields MATCH | same | 47753610458, 47753610422 |
| xq-evt dispatch `meta` (q_dispatch) | F1 token gap only | same | 47753848311 |
| xq-evt dispatch `script` (q_dispatch) | F1 token gap (s0), known `sender`/repository keys; all other fields MATCH | same | 47753847526 |
| xq-names branch push (tj-actions/branch-names@v9, github-slug-action@v5, checkout depth 0 + describe/rev-list/log) | MATCH | MATCH | 47754022657 |
| xq-names tag `xq-v3.0.0` (fresh) | F2 `commits` only | same | 47754573751 |
| xq-min-token | F1 | F1 | 47754029682 |
| xq-junit2 (action-junit-report@v5, `token: not-used`, `annotate_only`) | MATCH (outputs total/passed/skipped/failed, outcomes, 3 annotations with file/line); only #62 Node 20 warning and exit-code noise | same | 47755143028 |
| xq-min-tagtip (tag at branch head) | F2 (`base_ref`, `compare`); #58 | same + `release` job skipped | 47754248796 |
| xq-min-tagmid (tag at parent of head) | F2 (`compare`); #58 | same | 47754432737 |
| (GitHub only) tags xq-v1.2.4, xq-v1.2.5 on xq-evt commits | - | - | 47753822974, 47754007442 |

## Created remote refs

All 14 deleted on 2026-12-07 after the logs were in `out/` (`git ls-remote` for `refs/heads/fx/xq-*` and `refs/tags/xq-*` now returns 0 lines). To rerun, use `difftest.py all` / `findings/xq_tag.py` again (new fixture names if GitHub starts no run).

- fx/xq-meta
- fx/xq-misc
- tag xq-v1.2.3 (xq-evt tag run)
- tag xq-v1.2.4 (same commit, existing-commit check)
- fx/xq-evt (dispatch runs)
- tag xq-v1.2.5 (on fx/xq-evt head b8227ff)
- fx/xq-names
- fx/xq-min-token
- fx/xq-min-tagtip + tag xq-tip-1
- fx/xq-min-tagmid + tag xq-mid-1
- tag xq-v3.0.0 (xq-names fresh)
- fx/xq-junit2 (second round)
