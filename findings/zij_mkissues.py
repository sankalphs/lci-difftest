"""Build issues-zij.json from findings/zi.md #1 and findings/zj.md #1 (same root cause)."""
import json

R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'

body = f"""## Problem

Remote JavaScript actions that use the toolkit cache (`@actions/cache`) get no cache service in lci.
`cache.isFeatureAvailable()` is false, so these actions skip their cache work or warn. The run stays `ok` and lists no gap.

lci's own `actions/cache` shim keeps a per-run store that later jobs restore (ADR 0082). Toolkit users do not get this store.

Two effects:

1. **Cache lost between jobs of one run.** `denoland/setup-deno@v2` with `cache: true` saves in job `save`. Job `restore` (same run, `needs: save`) does not get the files.
2. **Action body skipped.** `Swatinem/rust-cache@v2` returns early (`if (!cache.isFeatureAvailable()) return;` in `src/restore.ts`). It does not export `CARGO_INCREMENTAL=0` or `CACHE_ON_FAILURE`. Its post step has `post-if: success() || env.CACHE_ON_FAILURE == 'true'`, so after a failed step lci skips the post step and GitHub runs it.

Also: extra warning annotations that GitHub does not have:

- `Failed to restore: getCacheEntry failed: Cache Service Url not found, unable to restore cache.`
- `Failed to save: reserveCache failed: Cache Service Url not found ...`
- `Caching is not available. Caching is skipped.` (setup-deno post steps, also when `cache` is not enabled; GitHub logs `Caching is not enabled` as info).

## Repro 1: setup-deno save, then restore in a later job (`fixtures/zi-min-toolkit-cache`)

`.lci.yml`: `remote_actions: true`

```yaml
name: toolkit-cache
on: push
jobs:
  save:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - shell: bash
        run: echo "DENO_DIR=$RUNNER_TEMP/denodir" >> "$GITHUB_ENV"
      - id: s
        uses: denoland/setup-deno@v2
        with: {{deno-version: v2.1.4, cache: true, cache-hash: '${{{{ github.sha }}}}'}}
      - shell: bash
        run: mkdir -p "$DENO_DIR" && echo "${{{{ github.sha }}}}" > "$DENO_DIR/zi-marker.txt"
  restore:
    needs: save
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - shell: bash
        run: echo "DENO_DIR=$RUNNER_TEMP/denodir" >> "$GITHUB_ENV"
      - id: s
        uses: denoland/setup-deno@v2
        with: {{deno-version: v2.1.4, cache: true, cache-hash: '${{{{ github.sha }}}}'}}
      - shell: bash
        run: |
          if [ "$(cat "$DENO_DIR/zi-marker.txt" 2>/dev/null)" = "${{{{ github.sha }}}}" ]; then echo "DIFF::restore.marker=this-run"; else echo "DIFF::restore.marker=missing"; fi
```

- Expected (GitHub, both OSes): the save post step logs `Cache saved with key: "deno-cache-..."`. The restore job logs `Cache key used: ...` and prints `restore.marker=this-run`. No warnings.
  {R}47712179029/job/146280233562 (ubuntu), {R}47712179029/job/146280233589 (windows)
- Actual (lci 5b2d0a9, Windows and WSL): `restore.marker=missing`, with the warnings above. Run `ok`, exit 0, no gap.

## Repro 2: Swatinem/rust-cache (`fixtures/zj-min-rust-cache`)

`.lci.yml`: `remote_actions: true`. A Cargo lib with no dependencies.

```yaml
name: zj-min-rust-cache
on: push
jobs:
  svc:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    steps:
      - uses: actions/checkout@v4
      - uses: Swatinem/rust-cache@v2
        id: rc
        with:
          save-if: false
          cache-on-failure: true
      - shell: bash
        run: |
          echo "DIFF::cache_hit=${{{{ steps.rc.outputs.cache-hit }}}}"
          echo "DIFF::CACHE_ON_FAILURE=${{CACHE_ON_FAILURE-unset}}"
          echo "DIFF::CARGO_INCREMENTAL=${{CARGO_INCREMENTAL-unset}}"
      - name: planted failure
        run: exit 1
```

- Expected (GitHub, {R}47712293579): rust-cache prints `Cache Configuration` and `... Restoring cache ...`. `CACHE_ON_FAILURE=true`, `CARGO_INCREMENTAL=0`, `cache_hit=false`. After the planted failure, `Post Run Swatinem/rust-cache@v2` runs.
- Actual (lci, Windows and WSL): the step prints only `Swatinem/rust-cache@v2: running with node ... from the lci tool cache`. `CACHE_ON_FAILURE=unset`, `CARGO_INCREMENTAL=unset`. The post step is `skipped` (`skip:if-false`).
- Control: a job that sets `CACHE_ON_FAILURE: 'true'` in its job env runs the post step on lci too. So post-if evaluation is correct; the missing cache service is the cause.
- The rust-cache step nested in `actions-rust-lang/setup-rust-toolchain` (`cache: true` is the default) behaves the same ({R}47711495933, job `arl`). Later builds differ: incremental compilation stays on.

## Likely cause

- `internal/runner/action.go` `runNode` builds the node action env from `r.processEnv`. The runner variables (`internal/runner/env.go`) have no `ACTIONS_CACHE_URL`, `ACTIONS_RESULTS_URL`, `ACTIONS_RUNTIME_TOKEN` or `ACTIONS_CACHE_SERVICE_V2`. lci serves no cache API.
- ADR 0042 says "no action cache" locally. ADR 0082 later added a per-run store for the `actions/cache` shim only. No ADR covers remote node actions.

## Fix idea

- Serve the per-run cache store (ADR 0082/0094) over the toolkit cache protocol (v2 twirp at `ACTIONS_RESULTS_URL` plus a runtime token) to remote node actions.
- Or at least list a gap / note when a remote node action reports that caching is not available, so the run does not look identical to GitHub.

## Possibly related (not confirmed)

lci's tool cache uses a `.lci-complete` marker; `@actions/tool-cache` uses `<arch>.complete`. Not tested whether a remote action's `tc.find` sees lci-installed tools.

lci version: 5b2d0a9 (after PR #139).
"""

issues = [
    {'key': 'zij1-toolkit-cache-service', 'fx': 'zi-min-toolkit-cache', 'label': 'enhancement',
     'title': 'Remote JavaScript actions get no cache service: setup-deno cache lost between jobs, Swatinem/rust-cache skips its body (no CARGO_INCREMENTAL/CACHE_ON_FAILURE, post step skipped), extra warnings, no gap',
     'body': body},
]
json.dump(issues, open('issues-zij.json', 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print(len(issues))
