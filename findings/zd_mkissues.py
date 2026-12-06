"""Build issues-zd.json from the child ZD findings (findings/zd.md)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

bytes_body = f"""The cached copy of a remote action (`remote_actions: true`) is not the repository's bytes. On GitHub the runner downloads a tarball.

## Problem 1: Windows: text files get CRLF (host `core.autocrlf=true`)

```yaml
on: push
jobs:
  crlf:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - uses: sankalphs/lci-difftest/crlf@fx/zd-actlib2
# crlf/action.yml (composite), no eol rules in .gitattributes; crlf/data.txt = "line1\\nline2\\n" (12 bytes):
#   - shell: bash
#     run: echo "DIFF::crlf.data_sum=$(cksum < "$GITHUB_ACTION_PATH/data.txt" | tr -s ' ' '-')"
```

- Expected (GitHub windows-latest, {R}47706606401/job/146262470624): `crlf.data_sum=1776605154-12` (LF).
- Actual (lci Windows, Git for Windows default system `core.autocrlf=true`): `2644903368-14` (CRLF). Every text file of the cached action has CRLF (`run.sh`, `action.yml`, `index.js`). WSL matches.
- Impact: an action that reads, hashes, copies or applies its own text files (templates, patches, checksums) sees other bytes. Git Bash still runs CRLF `.sh` files, so no step failed in the test.
- Likely cause: `internal/remote/remote.go:456-461` `download` runs `git checkout -q --detach <sha>` with the host git config. Fix idea: `-c core.autocrlf=false -c core.eol=lf` (or `git archive`). Existing cache entries keep CRLF, so they need a new cache key or a check.

## Problem 2 (low): the `.lci-fetched` marker is in the action repository root

- Expected (GitHub, {R}47706157582): listing the action repository root gives `.gitattributes,comp,difftest.json,js16,...`.
- Actual (lci, both OSes): `.gitattributes,.lci-fetched,comp,...`. For a root-level action the marker is in `GITHUB_ACTION_PATH` itself. An action that lists, archives or hashes its directory sees an extra file, and an action that writes into its directory can damage the marker.
- Likely cause: `internal/remote/remote.go:473` writes `fetchedMarker` into the commit directory. Fix idea: keep the marker next to the directory.

Related: #44 (empty marker), #69, Sathvikar01/lci#306."""

refs_body = f"""## Problem

`uses: owner/repo@refs/tags/<tag>`, `@refs/heads/<branch>`, `@tags/<tag>` and `@heads/<branch>` are skipped in lci. GitHub runs them.

```yaml
on: push
jobs:
  refs_tags:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - id: x
        uses: actions/hello-world-javascript-action@refs/tags/v1.1   # also @refs/heads/<b>, @heads/<b>, @tags/v1.1
      - if: always()
        shell: bash
        run: echo "DIFF::refs_tags.outcome=${{{{ steps.x.outcome }}}}"
```

`.lci.yml`: `remote_actions: true`.

- Expected (GitHub): all four forms run (`Download action repository 'actions/hello-world-javascript-action@refs/tags/v1.1' (SHA:ad41a6c2...)`), outcome `success`, `GITHUB_ACTION_REF` as written. Jobs: {R}47706617003/job/146262504252 (refs/tags), .../146262503936 (refs/heads), .../146262504206 (heads/), .../146262504212 (tags/).
- Actual (lci, Windows and WSL): step `skipped`, `skip:remote-action-unavailable`, note `no tag or branch of that name`, a gap.
- Shims too: `uses: actions/checkout@refs/tags/v4` runs on GitHub ({R}47707396477/job/146264990400); lci marks it `unsupported:invalid-step` (`ref not found: actions/checkout@refs/tags/v4`). ADR 0116's `Fetcher.Verify` uses the same resolve.

Likely cause: `internal/remote/remote.go:424-441` `resolve` asks `git ls-remote` only for `refs/tags/<ref>`, `refs/tags/<ref>^{{}}` and `refs/heads/<ref>`, so `refs/tags/v1.1` becomes `refs/tags/refs/tags/v1.1`. GitHub resolves full ref names and the `heads/` / `tags/` prefixes too."""

iffalse_body = f"""## Problem

GitHub resolves every `uses:` of a job in "Set up job", also for a step with `if: false`. A ref it cannot resolve fails the whole job before any step runs. lci does not resolve a step with `if: false` and lists no gap, so the run is green and `lci push` can post a green status for a commit whose job always fails on GitHub.

```yaml
on: push
jobs:
  missing-ref-if-false:
    strategy: {{ fail-fast: false, matrix: {{ os: [ubuntu-latest, windows-latest] }} }}
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - run: echo "DIFF::if_false.before=ran"
      - if: false
        uses: actions/hello-world-javascript-action@zd-no-such-ref
```

`.lci.yml`: `remote_actions: true`.

- Expected (GitHub, {R}47706621534/job/146262517871): the job fails in "Set up job": `##[error]Unable to resolve action actions/hello-world-javascript-action@zd-no-such-ref, unable to find version zd-no-such-ref`. No step runs.
- Actual (lci, Windows and WSL): `before` runs, the job is `success`, `lci run --json` is `ok: true`, and `gaps` does not list the step (`out/zd-err/*.json`: `coe` is listed, `iffalse` is not).

## Related design question (no change asked here)

For a step that runs, a missing ref, missing repo, short SHA (`@ad41a6c`), unknown 40-hex SHA or a subdir without an action file becomes a gap and the job stays green (ADR 0093/0116), while GitHub fails the job in "Set up job" ({R}47706621534/job/146262517576, {R}47706162842). The gap blocks `lci push` (ADR 0090), but the gap id is per action, so `accept_skips` for an action also hides a bad ref. lci's notes also differ: a short SHA gets `no tag or branch of that name` (GitHub: `the provided ref ... is the shortened version of a commit SHA, which is not supported`), and a missing repo is treated as "cannot ask the server".

Likely cause: `internal/planner/steps.go:186-191` `remoteAction` maps every `Remote` error to `ReasonRemoteActionUnavailable`; only `checkRefs` (`internal/cli/remote.go:62`) tells `remote.ErrNotFound` apart; steps with `if: false` are not resolved. Fix idea: resolve every `uses:` of the job (also `if: false`) and make a not-found ref a job failure, as GitHub does.

Related: Sathvikar01/lci#822, #519."""

issues = [
    {'key': 'zd14-remote-action-bytes', 'fx': 'zd-min-crlf',
     'title': 'Remote action cache copy differs from the repository: CRLF on Windows (host core.autocrlf), .lci-fetched marker in the action root',
     'body': bytes_body},
    {'key': 'zd2-remote-action-full-refs', 'fx': 'zd-min-refs',
     'title': 'uses: owner/repo@refs/tags/<t> / refs/heads/<b> / tags/ / heads/ skipped (remote actions and shims); GitHub runs them',
     'body': refs_body},
    {'key': 'zd3-remote-action-if-false-ref', 'fx': 'zd-min-notfound',
     'title': 'Unresolvable action ref on an if: false step: no gap, green run; GitHub fails the job in Set up job',
     'body': iffalse_body},
]
json.dump(issues, open('issues-zd.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
