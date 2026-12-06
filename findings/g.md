# Findings: prefix `g` (lci modes `--hosted`/`--isolate`, realistic multi-job projects)

lci versions:
- Windows: `lci 0.0.0-dev+1bd0c06 (1bd0c06512a03d9ca4c49d5c8c7456fe50a05297, 2026-12-06T09:55:32Z, go1.27.4, windows/amd64, ldflags)`
- WSL: `lci 0.0.0-20261206102113-bfbcbe4062fd (bfbcbe4062fdff3576ab3e6109373301aee273fb, 2026-12-06T10:21:13Z, go1.27.4, linux/amd64, buildinfo)`

Reproduce any finding: `cd D:\Coding\lci-difftest; python harness/difftest.py all <fixture>` (the fixture's `difftest.json` gives the `lci_args`).
Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.


## 1. `needs.*` lists the needed jobs in random order; GitHub uses the order of the `needs:` list

- OS: both (also default mode, no flags).
- Minimal fixture: `g-min-needs-order` (run https://github.com/sankalphs/lci-difftest/actions/runs/47646989873). Found in `g-nodets` (`join(needs.*.result, ',')`, run 47646426071).
- Workflow (5 jobs `lint`, `typecheck`, `build`, `test`, `pack`, each sets output `name` to its id):
  ```yaml
  summary:
    needs: [pack, build, lint, test, typecheck]
    runs-on: ubuntu-latest
    steps:
      - run: echo "names=${{ join(needs.*.outputs.name, ',') }}"
  ```
- Steps: put it in a repo, commit, run `lci run --json --no-cache` 4 times, then `lci logs order.yml/summary --step 1`.
- Expected (GitHub): `pack,build,lint,test,typecheck`, the order of the `needs:` list, every run.
- Actual (lci): the order changes from run to run. Windows: `typecheck,pack,build,lint,test`; Linux: `build,lint,test,typecheck,pack`. 4 local Windows runs gave 2 different orders. `join(needs.*.result, ',')` in a summary job gives a different string on GitHub and locally.
- Likely cause: `internal/expr/expr.go:289` builds `needs` as `map[string]exprparser.Needs` from the map `c.Needs`. The `.*` filter then walks a Go map (random order). `filterStart` (`internal/expr/rewrite.go:1388`) sorts other maps, but it does not take this type, and sorted order is also wrong here. Keep the order of the job's `needs:` list.
- Duplicates: none. Close: Sathvikar01/lci #561 (CLOSED, "filterStart skips map[string]string contexts") and #588 (CLOSED, "JSON object key order changes during expression evaluation"); neither covers `needs.*` order. sankalphs/lci has no #561/#588.

## 2. actions/checkout `ref` output is the SHA when `ref:` is a commit SHA; GitHub gives an empty `ref`

- OS: both. Default mode and `--isolate`/`--hosted`.
- Minimal fixtures: `g-min-co-ref-sha` (default mode, run https://github.com/sankalphs/lci-difftest/actions/runs/47646971210) and `g-min-co-ref-sha-iso` (`--isolate`, run 47646976702). Found in `g-hosted-checkout` and `g-isolate-checkout` (job `by-sha`).
- Workflow:
  ```yaml
  - uses: actions/checkout@v4
    id: sha
    with:
      ref: ${{ github.sha }}
  - run: echo "${{ steps.sha.outputs.ref == '' }}"
  - name: fails when the ref output is not empty
    if: steps.sha.outputs.ref != ''
    run: exit 1
  ```
- Expected (GitHub): `true`; the last step is skipped and the job passes. actions/checkout `input-helper.ts` moves a 40-hex `ref` into `commit` and sets `ref` to `''`.
- Actual (lci): `false` (`ref` = the SHA); the last step runs and the job fails. `commit` is correct. `ref: ${{ github.ref }}` and no `ref` match GitHub.
- Likely cause: `internal/shims/checkout.go:102-105` (shared workspace) and `:194-197` (fresh checkout) copy any non-empty `ref` input to the output. Give `""` when the input is a full commit SHA.
- Duplicates: none ("checkout ref output", "checkout outputs.ref sha" on both repos).

## 3. `--hosted` does not set `ImageOS` and `ImageVersion`

- OS: both.
- Minimal fixture: `g-min-hosted-imageos` (`lci run --hosted`, run https://github.com/sankalphs/lci-difftest/actions/runs/47646985403). Found in `g-hosted-layout`, `g-isolate-layout`.
- Workflow:
  ```yaml
  - shell: bash
    run: |
      echo "has_ImageOS=$([ -n "$ImageOS" ] && echo y || echo n)"
      echo "has_ImageVersion=$([ -n "$ImageVersion" ] && echo y || echo n)"
  ```
- Expected (GitHub): `y` and `y` on `ubuntu-latest` and `windows-latest`: the hosted image sets both machine variables.
- Actual (lci `--hosted`): `n` and `n` on both. ADR 0082 says `--hosted` "acts as a GitHub-hosted runner", and `internal/runner/env.go:271` already sets other image variables (`RUNNER_ENVIRONMENT`, `AGENT_TOOLSDIRECTORY`) under `--hosted`. Scripts and JavaScript actions that read `process.env.ImageOS` see nothing. Note: `${{ env.ImageOS }}` is empty on GitHub too (the `env` context has no machine variables), and both sides match for it.
- Likely cause: `internal/runner/env.go:271-275` (the `r.opt.Hosted` block) has no `ImageOS`/`ImageVersion`. Low impact. GitHub's values were not printed (only set/unset); the logs show images Ubuntu 26.04 and `windows-2025-vs2026`.
- Duplicates: none ("ImageOS" on both repos).

## 4. A fresh checkout on a Linux leg writes local `core.autocrlf=false` and `core.eol=lf`, so the user's git settings do not apply

- OS: linux legs. Measured in WSL only; the source (`fresh.go:158`, condition on the leg label, not the host) gives the same write for a Linux leg on a Windows host. `--isolate` and `--hosted`.
- Minimal fixture: `g-min-co-config` (`lci run --isolate`, own `.gitattributes` with only `*.bin binary`; run https://github.com/sankalphs/lci-difftest/actions/runs/47647238882). Found in `g-hosted-checkout`, `g-isolate-checkout` (`local_keys`, `autocrlf`).
- Workflow:
  ```yaml
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - run: |
        git config --local --get core.autocrlf || echo unset
        export GIT_CONFIG_GLOBAL="$RUNNER_TEMP/gitconfig-test"
        git config --global core.autocrlf input
        printf 'a\r\nb\r\n' > new.txt
        git add new.txt
        git ls-files --eol new.txt   # first field
  ```
- Expected (GitHub): `unset`, then `i/lf`: the global `core.autocrlf input` normalizes the new file.
- Actual (lci): `false`, then `i/crlf`: the local `core.autocrlf=false` and `core.eol=lf` that lci wrote override the global setting, and the CRLF file goes into the index (and into a commit or a `git diff` check of the job).
- Likely cause: `internal/shims/fresh.go:158-167` with `internal/shims/gitfiles.go:97` `setCoreLF` write the two keys into `.git/config` for every Linux/macOS leg, on any host. The fix for #306 (Git for Windows `core.autocrlf=true` on a substituted Linux leg) needs them only when the host git has an autocrlf/eol setting; it could also pass them as `git -c` to the checkout only. ADR 0123 lists this write only as a mechanism (lci writes the keys itself instead of running `git config`); no ADR weighs the effect on user git settings.
- Duplicates: none open. Origin: #306 on Sathvikar01/lci ("--isolate worktrees inherit core.autocrlf=true"), closed; this is a side effect of its fix.

## 5. A fresh checkout does not set `gc.auto=0` in the clone

- OS: both. `--isolate` and `--hosted`.
- Minimal fixture: `g-min-co-config` (run https://github.com/sankalphs/lci-difftest/actions/runs/47647238882).
- Workflow: `actions/checkout@v4`, then `git config --local --get gc.auto || echo unset`.
- Expected (GitHub): `0`. actions/checkout `git-source-provider.ts` runs `git config --local gc.auto 0` after `git init`.
- Actual (lci): `unset`. A job that commits or fetches can start an automatic gc in the workspace; `git config --list` differs.
- Likely cause: `internal/shims/fresh.go` (`freshCheckout`, after `remote add origin`) does not set `gc.auto 0`. ADR 0123 passes `maintenance.auto=false` only on lci's own fetch command line. Low impact.
- Duplicates: none ("gc.auto" on both repos).

## Ruled out (not bugs)

- `--hosted` on Windows: workspace and `RUNNER_TEMP` are temp directories (`ws_base_is_repo`, `temp_base`, `temp_beside_repo_dir`). ADR 0083 gives the runner layout only on Linux and macOS.
- `--hosted` on Linux: `RUNNER_TOOL_CACHE` is lci's tool cache, not `/opt/hostedtoolcache`: WSL user cannot write `/opt` (ADR 0083 "when this user can write it"). All other layout keys matched: `$HOME/work/<repo>/<repo>`, `$HOME/work/_temp`, `RUNNER_WORKSPACE`, umask `0022`, 0644/0755 modes, env files, event file and step script in `RUNNER_TEMP`.
- `--isolate` without `--hosted`: temp directories, `runner.environment=self-hosted`, no `AGENT_TOOLSDIRECTORY` (ADR 0082/0083; `internal/runner/env.go:271` sets it only for `--hosted`).
- `core.symlinks` in the Windows clone's local config: `git init` writes it on a host without symlink rights (environment).
- `g-hosted-pylib` (first `g-pylib` shape): `lint` and `build` are `ubuntu-latest` only, so with `--os-policy strict` the Windows legs depend on a skipped job; Windows legs not compared. `g-pylib` was rerun with an OS matrix: Windows `build` hit a host `MemoryError` in pip (environment). Linux `report` lists only the Linux result artifacts, because each lci side runs only its own OS legs.
- `g-mono` `pkg ${{ matrix.pkg.name }}` "only in lci" on the other OS: the job of the other OS's workflow is skipped and reported unexpanded (#39 / #38 family; harness does not drop it because GitHub names the legs `pkg api`, `pkg shared`).
- `g-gosvc` Windows build failed in batch 1 with `fatal error: runtime: cannot allocate memory` in the Go compiler (8 fixtures in parallel). Host memory, not lci; rerun alone.
- No leaks between jobs with `--isolate`/`--hosted` (workspace and `RUNNER_TEMP` files of an earlier job, and between two local runs with the stable slots of ADR 0122, checked on Windows by hand).
- Matched for both modes, both OSes: workspace empty before checkout, a file made before checkout is removed, `fetch-depth` 1 and 0 for branch, upstream, origin URL and fetch refspec (depth itself is not distinguished: one root commit gives the same `is-shallow`, count and tags at any depth; my `has_remote_branch`/`has_origin_main` probes were broken by a redirect and are not compared), `ref: <sha>` gives a detached HEAD, `ref: <branch name>`, `path: sub/dir`, `clean: false`, a second checkout cleans untracked files, sparse-checkout cone, `git status --porcelain` empty, line endings on Windows (`autocrlf=true`, `i/lf w/crlf`, CRLF file and binary file kept), `outputs.commit`.

Not covered: `submodules:` (the harness pushes one root commit and cannot commit a gitlink), `fetch-depth` effects that need history or tags.

## Fixtures run

fixture | lci args | windows | linux | notes
--- | --- | --- | --- | ---
g-hosted-layout | --hosted | 5 diffs | 2 diffs | ImageOS (#3); Windows layout (ADR 0083); Linux tool cache path (env)
g-isolate-layout | --isolate | 8 diffs | 12 diffs | ImageOS (#3); temp dirs, self-hosted (design)
g-hosted-checkout | --hosted | 12 diffs | 17 diffs | ref output (#2), gc.auto (#5), autocrlf/eol (#4)
g-isolate-checkout | --isolate | 12 diffs | 17 diffs | ref output (#2), gc.auto (#5), autocrlf/eol (#4)
g-pylib | - | 7 diffs | 2 diffs | rerun with OS matrix on lint/build (run 47647674579): Windows lint and 6 test legs MATCH; Windows `build` failed in `pip install` with a host `MemoryError` (1.4 GB commit memory free), so `check-dist` skipped. Linux: `report` misses the Windows result artifacts (each lci side runs only its own OS legs)
g-hosted-pylib | --hosted | 6 diffs | 2 diffs | old shape (ubuntu-only lint): Windows legs not compared; Linux as g-pylib
g-nodets | - | MATCH | 1 diffs | needs.* order (#1)
g-isolate-nodets | --isolate | MATCH | MATCH | the random `needs.*` order (#1) matched by chance
g-gosvc | - | MATCH | MATCH | batch 1 Windows OOM; rerun alone MATCH
g-hosted-gosvc | --hosted | MATCH | MATCH | 
g-mono | - | 1 diffs | 1 diffs | #39 family, other-OS job unexpanded
g-hosted-mono | --hosted | 1 diffs | 1 diffs | #39 family, other-OS job unexpanded
g-min-needs-order | - | 2 diffs | 1 diffs | #1; Windows `summary` cancelled on GitHub by fail-fast (its planted failure), not lci
g-min-co-ref-sha | - | 5 diffs | 5 diffs | #2
g-min-co-ref-sha-iso | --isolate | 5 diffs | 5 diffs | #2
g-min-co-config | --isolate | 1 diffs | 4 diffs | #4, #5
g-min-hosted-imageos | --hosted | 2 diffs | 2 diffs | #3

17 fixtures, 7 of 34 sides MATCH (g-pylib run twice). Every other diff is a finding above or listed under "Ruled out".
