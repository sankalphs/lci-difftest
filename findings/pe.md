# PE: cache-mode, checkout parity, artifact jobs, timeouts, job permissions (batches 10-12)

lci main e0abca6, Linux (Ubuntu 24.04). Old build for "(main only)": 5b2d0a9. Linux only. All fixtures ran with `--isolate` except where a command says otherwise.

## 1. A called workflow whose `cache-mode` asks for more than its caller gives runs green; GitHub refuses the caller at start (startup_failure)

- OS: Linux tested; the code is the same on every OS. Severity: medium (false green).
- Minimal workflow:

```yaml
# .github/workflows/read-jwrite.yml
on: push
jobs:
  up:
    cache-mode: read
    uses: ./.github/workflows/c-jwrite.yml
---
# .github/workflows/c-jwrite.yml
on: workflow_call
jobs:
  j:
    runs-on: ubuntu-latest
    cache-mode: write
    steps:
      - run: echo "DIFF::ran=1"
```

- Expected (GitHub) and actual (lci), one caller file per case, fixture `pe-min-cmcall`:

  | caller `cache-mode` | called workflow | GitHub | lci |
  |---|---|---|---|
  | `read` | job `write` | startup_failure, no job, run https://github.com/sankalphs/lci-difftest/actions/runs/51239773688 | success |
  | `read` | workflow-level `write` | startup_failure, https://github.com/sankalphs/lci-difftest/actions/runs/51239773710 | success |
  | `read` | job `write-only` | startup_failure, https://github.com/sankalphs/lci-difftest/actions/runs/51239773647 | success |
  | `write-only` | job `read` | startup_failure, https://github.com/sankalphs/lci-difftest/actions/runs/51239773657 | success |
  | `none` | job `read` | startup_failure, https://github.com/sankalphs/lci-difftest/actions/runs/51239773687 | success |
  | `read`, call job with `if: false` | job `write` | startup_failure, https://github.com/sankalphs/lci-difftest/actions/runs/51239773681 | skipped |
  | `read` | `read` | success, https://github.com/sankalphs/lci-difftest/actions/runs/51239773747 | success |
  | `read` | `none` | success, https://github.com/sankalphs/lci-difftest/actions/runs/51239773673 | success |
  | `none` | no `cache-mode` | success, https://github.com/sankalphs/lci-difftest/actions/runs/51239773770 | success |
  | not set | job `write` | success, https://github.com/sankalphs/lci-difftest/actions/runs/51239773658 | success |

  The caller value can also be at the workflow level (fixture `pe-cmcall`, `c4.yml`: startup_failure, https://github.com/sankalphs/lci-difftest/actions/runs/51239126799). A called
  workflow without `cache-mode` takes the mode of the caller on both sides.
- So `cache-mode` works as `permissions:` does (#205, #757): a call can only keep or lower the access, and more is an error, not a limit.
- Actual: `lci run --json` exits 0 with `ok: true`; the called job runs with the lower of the two modes.
- Likely cause: `internal/workflow/call.go:501` takes `LimitCacheMode(caller, callee)` and has no check like the one for permissions
  (`call.go:297`, `call.go:307`). ADR 0173 says "A reusable workflow gets no more access than its caller"; it does not name the refusal.
- Not a regression: 5b2d0a9 refuses every file with `cache-mode`.
- Duplicates: none. Related: #723 (closed, the key was refused), #205, #757 (closed, the same rule for `permissions:`).

### Reproduce

- `git clone -b fx/pe-min-cmcall https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --isolate`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 harness/linux_host.py all pe-min-cmcall`.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## 2. --isolate: on an annotated tag push, checkout v4/v5 (and v6.0.0/v6.0.1) keeps the tag object; on GitHub the tag points at the commit, so the tag message is gone and `git describe` fails (false green)

- OS: Linux tested, `--isolate`. Severity: medium (false green in release jobs, which run only on tags).
- Minimal workflow:

```yaml
name: rel
on: push            # push an annotated tag: git tag -a v1 -m 'Release notes: first'
permissions:
  contents: read
jobs:
  notes:
    if: github.ref_type == 'tag'
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        depth: [1, 0]
    steps:
      - uses: actions/checkout@v5
        with: {fetch-depth: '${{ matrix.depth }}'}
      - run: |
          t="$GITHUB_REF_NAME"
          echo "DIFF::d${{ matrix.depth }}.type=$(git cat-file -t "refs/tags/$t")"
          echo "DIFF::d${{ matrix.depth }}.subject=$(git tag -l "$t" --format='%(contents:subject)')"
      - name: The release notes are the message of the annotated tag
        run: git tag -l "$GITHUB_REF_NAME" --format='%(contents)' | grep '^Release notes'
      - run: git describe --exact-match
  branch:
    if: github.ref_type == 'branch'
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::branch=1"
```

- Expected (GitHub): `actions/checkout` v4, v5, v6.0.0 and v6.0.1 fetch the tag of the event as `+<github.sha>:refs/tags/<tag>`. `github.sha`
  is the commit, so in the clone `refs/tags/<tag>` is a lightweight tag. `git cat-file -t` gives `commit`, `%(contents)` is the message
  of the commit, `git describe --exact-match` fails. With `fetch-depth: 0` the action first gets the tag object, sees that it is not
  the commit, and fetches the tag again in the same way. v6.0.2 fixed it; v6 and v7 keep the tag. (v6.0.0 by its source only.)
  - Real push of an annotated tag: run https://github.com/sankalphs/lci-difftest/actions/runs/47974785368 (tag `wb-t2`; `github.event.after` is the tag object 4f99769b, `github.sha` is d87691e3).
    The log of `actions/checkout@v4` has `fetch --no-tags ... --depth=1 origin +d87691e3...:refs/tags/wb-t2`, and
    `git cat-file -t refs/tags/wb-t2` prints `commit`.
  - All versions and both depths: run https://github.com/sankalphs/lci-difftest/actions/runs/51239767864 (fixture `pe-anntag-gh`). It runs the released `dist/index.js` of each version on a GitHub
    runner with the ref and commit of an existing annotated tag as `GITHUB_REF` and `GITHUB_SHA`:

    | version | depth 1 | depth 0 |
    |---|---|---|
    | v4, v5, v6.0.1 | `commit`, subject `feat: library`, describe fails | the same |
    | v6, v7 | `tag`, subject `release 1.2.0`, describe gives the tag | the same |

- Actual (lci, `--tag pe-v1 --isolate`, checkout v5): `type=tag`, `subject=Release notes: first` for depth 1 and 0; the notes step and
  `git describe --exact-match` pass; run ok. On GitHub both steps fail.
- Impact: a release job that takes its notes from the tag message (`git tag -l --format='%(contents)'`), or its version from `git describe`
  without `--tags`, is green in lci and red (or publishes the commit message) on GitHub.
- Likely cause: `internal/shims/fresh.go:317` adds the refspec `+<tag>:<tag>` for every version (`+refs/tags/*:refs/tags/*` for depth 0).
- Not a regression: 5b2d0a9 gives the same values. The shared workspace keeps the tags of the user (ADR 0040); this is about `--isolate`.
- Duplicates: none. Related: #121 (closed, `fetch-tags` of v4/v5), #718, #717 (closed).

### Reproduce

- `git clone -b fx/pe-min-anntag https://github.com/sankalphs/lci-difftest && cd lci-difftest && git checkout -q --detach && git tag -a pe-v1 -m "Release notes: first" && lci run --json --os-policy strict --no-cache --isolate --tag pe-v1`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 harness/linux_host.py all pe-min-anntag`.
- On a branch push only the job `branch` runs; the local tag above starts the job `notes`. To see GitHub, push the annotated tag.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## 3. (main only) A job with `permissions: contents: read` gets `GIT_CONFIG_COUNT` in its env; simple-git refuses it and every git call of the step fails (false red)

- OS: Linux tested; the code is the same on every OS. Severity: medium (false red; `permissions: contents: read` is the usual setting of a CI workflow).
- Minimal workflow (`tagnotes.js` reads the last commit with `simpleGit().env({...process.env, TZ: 'UTC'})`, simple-git 3.36.0):

```yaml
name: ci
on: push
permissions:
  contents: read
jobs:
  notes:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: {node-version: 22}
      - run: npm install --no-audit --no-fund --silent
      - run: node tagnotes.js
  control:                        # no permissions limit on contents: passes on both
    runs-on: ubuntu-latest
    permissions: {contents: write}
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-node@v5
        with: {node-version: 22}
      - run: npm install --no-audit --no-fund --silent
      - run: node tagnotes.js
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/51240275163): both jobs pass, `DIFF::notes=fixture pe-min-simplegit`. No step env has `GIT_CONFIG_COUNT`.
- Actual (lci): job `notes` fails; job `control` (`contents: write`) passes:

```
GitPluginError: Use of "GIT_CONFIG_COUNT" is not permitted without enabling allowUnsafeConfigEnvCount
```

- simple-git checks the env that the program gives to it (`.env(...)`). `EndBug/add-and-commit@v11` does this for each git call
  (`git.env(gitChildEnv())` with a copy of `process.env`), so it fails in such a job too (by its source; not run here).
- Likely cause: `internal/runner/jobtoken.go:57` (`addPushRefusal`, 6dacacb) adds `GIT_CONFIG_COUNT`, `GIT_CONFIG_KEY_<n>` and `GIT_CONFIG_VALUE_<n>` to
  each host step of a job whose permissions refuse a push, also when no step pushes. ADR 0189 names the variables as a difference, but
  not that tools fail on them. This is the effect of #762 again (there `GIT_CONFIG_GLOBAL`, removed by ADR 0175).
- "(main only)": 5b2d0a9 passes both jobs.
- Duplicates: none open. #762 (closed) is the same symptom from another variable and another cause.

### Reproduce

- `git clone -b fx/pe-min-simplegit https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --isolate`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 harness/linux_host.py all pe-min-simplegit`.
- The env of the shell that starts lci must have no `GIT_CONFIG_COUNT`, `GIT_EDITOR`, `EDITOR` or `PAGER`: they reach the steps (ADR 0032) and simple-git refuses them too.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## 4. (main only) In a job with `permissions: contents: read`, `git remote -v` and `git remote get-url --push` print `https://lci-permissions@github.com/...`; scripts that read the push URL fail

- OS: Linux tested; the code is the same on every OS. Severity: medium-low (false red).
- Minimal workflow (`notes.py` makes a compare link from `git remote get-url --push origin` and exits 1 when the URL is not
  `https://github.com/<owner>/<repo>` or the SSH form):

```yaml
name: ci
on: push
permissions:
  contents: read
jobs:
  notes:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - if: always()
        run: echo "DIFF::remote=$(git remote -v | grep push | cut -f2)"
      - run: python3 notes.py
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/51239784135): `https://github.com/sankalphs/lci-difftest (push)`; `notes.py` passes.
- Actual (lci): `https://lci-permissions@github.com/sankalphs/lci-difftest (push)`; `notes.py` exits 1 (`origin is not a GitHub repository`), the job fails.
- The same with `permissions: {}` and for a remote that a step adds (fixture `pe-rel`, run https://github.com/sankalphs/lci-difftest/actions/runs/51239147497, jobs `noperm` and `notes`). A Node
  tool that uses simple-git `getRemotes(true)` gets the same URL. A job with `contents: write` is right.
- An SSH remote changes its scheme too: `git@github.com:o/r.git` is printed as `https://lci-permissions@github.com/o/r.git`.
- Likely cause: the `url.<refused>.pushInsteadOf` entries of `internal/runner/jobtoken.go:35` (`pushRefusalConfig`, 6dacacb). git applies
  `pushInsteadOf` when it prints a URL, not only when it pushes. ADR 0189 does not name this effect. Release tools commonly read `git remote -v` or
  the push URL to find the repository.
- "(main only)": 5b2d0a9 prints the plain URL and passes.
- Duplicates: none (`pushInsteadOf`, `get-url`, `lci-permissions`). Related: #812 (closed, the fix that added it).

### Reproduce

- `git clone -b fx/pe-min-pushurl https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --isolate`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 harness/linux_host.py all pe-min-pushurl`.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## 5. (main only) A push with the job's own SSH key or credential helper is refused under `permissions: contents: read`, and a workflow-level `GH_TOKEN` gives a false `token:` gap; GitHub limits only GITHUB_TOKEN

- OS: Linux tested; the code is the same on every OS. Severity: medium (false red for release bots; a false gap stops `lci push`).
- Minimal workflows (`ci.yml`, `wfenv.yml`). The ssh command is a stub that only records that git called it, and the push is a `--dry-run`:

```yaml
name: ci
on: push
permissions:
  contents: read
jobs:
  # A release bot pushes with a deploy key. permissions: limits only GITHUB_TOKEN, not the key.
  # The ssh command is a stub that only records the call, and the push is a --dry-run.
  deploykey:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {persist-credentials: false}
      - run: |
          printf '#!/bin/sh\necho yes > "%s/asked"\nexit 255\n' "$RUNNER_TEMP" > "$RUNNER_TEMP/ssh.sh"
          chmod +x "$RUNNER_TEMP/ssh.sh"
      - env: {GIT_SSH_COMMAND: '${{ runner.temp }}/ssh.sh'}
        run: |
          git remote set-url origin "git@github.com:$GITHUB_REPOSITORY.git"
          echo "DIFF::pushurl=$(git remote get-url --push origin)"
          git push --dry-run origin HEAD:refs/heads/fx/pe-x >/dev/null 2>&1 || true
          echo "DIFF::ssh-used=$(cat "$RUNNER_TEMP/asked" 2>/dev/null || echo no)"
```

```yaml
name: wfenv
on: push
permissions:
  contents: read
env:
  GH_TOKEN: dummy-bot-token      # a bot token for gh, at the workflow level
jobs:
  own:
    runs-on: ubuntu-latest
    steps:
      - run: |
          [ "$(gh auth token)" = "$GH_TOKEN" ] && echo "DIFF::gh-token=bot" || echo "DIFF::gh-token=other"
```

- Expected (GitHub):
  - `ci.yml`, run https://github.com/sankalphs/lci-difftest/actions/runs/51242375800: the push URL is `git@github.com:...` and git calls ssh: `DIFF::ssh-used=yes`. A deploy key with write access
    then decides about the push; the `permissions:` of the job do not apply to it.
  - `wfenv.yml`, run https://github.com/sankalphs/lci-difftest/actions/runs/51242375852: `gh` uses the bot token, `DIFF::gh-token=bot`.
- Actual (lci):
  - `ci.yml`: the push URL is `https://lci-permissions@github.com/...`; ssh is not called: `DIFF::ssh-used=no`. The key is never used.
  - `wfenv.yml`: `gh` uses the bot token too (`DIFF::gh-token=bot`), but `result.gaps` has `token:wfenv.yml/own`, reason `unsupported:gh-host-login`.
- Other credentials of the job have the same problem. By-hand check with a local HTTP git server that asks for a password (origin on that server, `contents: read`,
  `git push --dry-run origin`): the server accepts the user `bot`, but the push fails with exit 128 when the job gives the bot login with `git config --local
  credential.helper <script>` (the script is not asked), with `~/.netrc`, or with `GIT_ASKPASS`. On GitHub git asks the credential helper of the job
  (`cred.origin` = `asked yes`, run https://github.com/sankalphs/lci-difftest/actions/runs/51240257539, fixture `pe-perm`).
- Likely cause: `OwnToken` (`internal/workflow/permissions.go:170`) sees only `with:` inputs with `token` in the name or `ssh-key`, and `GH_TOKEN`/`GITHUB_TOKEN` in the env
  of the job or a step. It does not see the `env:` of the workflow, an SSH agent action (`ssh-private-key:` input), a key that a step writes, or
  a credential helper. `pushRefusalConfig` (`internal/runner/jobtoken.go:35`) then rewrites the SSH URL and resets the credential helpers for the push URL.
  ADR 0189 says that a token "that a step writes" still goes to the server; that is true only for an extraheader.
- "(main only)": 5b2d0a9 gives `ssh-used=yes` and no gap.
- Duplicates: none. Related: #812 (closed).

### Reproduce

- `git clone -b fx/pe-min-owncred https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --isolate`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 harness/linux_host.py all pe-min-owncred`.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## 6. (main only) (low) The word `gh` in a comment or a string of a `run:` step gives a `token:` gap (unsupported:gh-host-login) under `permissions: contents: read`

- OS: Linux tested; the code is the same on every OS. Severity: low (no wrong result, but the gap stops `lci push` and `lci post` until the id is in `accept_skips`, ADR 0189).
- Minimal workflow:

```yaml
name: ci
on: push
permissions:
  contents: read
jobs:
  notes:
    runs-on: ubuntu-latest
    steps:
      - run: |
          # The publish job runs gh release create; this job only writes the notes.
          echo "notes" > notes.md
          echo "DIFF::notes=$(wc -l < notes.md)"
  hint:
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::hint=run gh auth login first"
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/51242379964): both jobs pass; no step calls `gh`.
- Actual (lci, no `GITHUB_TOKEN` secret): both jobs pass, and `result.gaps` has `token:ci.yml/notes` and `token:ci.yml/hint`, reason `unsupported:gh-host-login`.
- Likely cause: `ghCallRe` (`internal/runner/jobtoken.go:81`) matches `gh` after any blank, also in a comment, in `echo` text and in a here-document.
- "(main only)": 5b2d0a9 gives no gap.
- Duplicates: none. Related: #812 (closed).

### Reproduce

- `git clone -b fx/pe-min-ghword https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache --isolate`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 harness/linux_host.py all pe-min-ghword`.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## 7. (low) --isolate: checkout `submodules:` does not persist the credentials (extraheader or includeIf) or `gc.auto=0` in the submodules; actions/checkout does

- OS: Linux tested, `--isolate --secret GITHUB_TOKEN`. Severity: low (false red for a step that fetches in a private submodule).
- Minimal workflow (`sub` is a submodule on github.com):

```yaml
name: ci
on: push
jobs:
  sub:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5       # persist-credentials: true is the default
        with: {submodules: true}
      - run: |
          has(){ git -C "$1" config --get-all http.https://github.com/.extraheader >/dev/null && echo yes || echo no; }
          echo "DIFF::root=$(has .)"
          echo "DIFF::sub=$(has sub)"
          echo "DIFF::sub-gc=$(git -C sub config --local gc.auto || echo unset)"
```

- Expected (GitHub, run https://github.com/sankalphs/lci-difftest/actions/runs/51242529441): `root=yes`, `sub=yes`, `sub-gc=0`.
- Actual (lci, with a dummy `GITHUB_TOKEN` secret): `root=yes`, `sub=no`, `sub-gc=unset`.
- Names of the local keys of the submodule (fixture `pe-creds`, run https://github.com/sankalphs/lci-difftest/actions/runs/51241519037):

  | version | GitHub | lci |
  |---|---|---|
  | v5 | `gc.auto`, `http.https://github.com/.extraheader`, `url.https://github.com/.insteadof` (2 values) | `url.https://github.com/.insteadof` (1 value) |
  | v6 | `gc.auto`, `includeif.gitdir:<workspace>/.git/modules/sub.path`, `includeif.gitdir:/github/workspace/.git/modules/sub.path`, `insteadof` (2 values) | `insteadof` (1 value) |

  The second `insteadof` value is `org-<owner id>@github.com:`.
- Effect: a later `git -C sub fetch`, `git submodule update --remote` or `git submodule foreach git fetch --tags` in a private submodule has the job token
  on GitHub, and only the credentials of the host (or none) in lci.
- Also seen: the v6 file `RUNNER_TEMP/git-credentials-<uuid>.config` has mode 0644 on GitHub and 0600 in lci.
- Likely cause: `updateSubmodules` (`internal/shims/fresh.go:1023`) writes only the `insteadOf` key; `persistCredentials` (`fresh.go:1208`) writes only the config of the
  root clone. The action also runs `git submodule foreach 'git config --local gc.auto 0'` and `configureSubmoduleAuth`.
- Not a regression: 5b2d0a9 gives the same.
- Duplicates: none. Related: #538 (closed, `insteadOf` in submodules), #801, #802, #69 (closed).

### Reproduce

- `git clone -b fx/pe-min-subcred https://github.com/sankalphs/lci-difftest && cd lci-difftest && GITHUB_TOKEN=dummy lci run --json --os-policy strict --no-cache --isolate --secret GITHUB_TOKEN`, then compare the jobs and the `DIFF::` lines with the GitHub run above.
- Or, with the harness on the `main` branch of that repository: `python3 findings/pe_pub.py pe-min-subcred`.

Found by differential testing against GitHub-hosted runners. Version: lci main e0abca6, Linux (Ubuntu 24.04). Windows was not tested.

## Comment candidates

- #741 (closed): `pe_c741.md`. Background process still killed when the hanging command holds the output.
- #812 (closed): `pe_c812.md`. Push refusal passed by another URL spelling.

## Fixtures

| fixture | content | linux | GitHub runs |
|---|---|---|---|
| pe-cmsyn | cache-mode values: expression, case, empty, null, matrix, key case (12 files) | MATCH | 51239134821 and others |
| pe-cmcall | cache-mode through reusable calls; ACTIONS_CACHE_MODE of a node action | finding 1 | 51239126799, 51239126829, 51239127000 |
| pe-min-cmcall | 13 caller/called pairs | finding 1 | 51239773688 and others |
| pe-cmuse | go build cache; restore/save/lookup-only/fail-on-cache-miss under each mode; setup-python cache under none; planted go bug | MATCH | 51240269330, 51240269298, 51240269347 |
| pe-cov | python coverage of 2 legs, combined in a reusable workflow; planted bug | MATCH (100 %) | 51239133663 |
| pe-slot | artifact jobs that share one slot after a job that spoils its clone (tags, stash, hooks, modes, config) | MATCH (`branches` in .git: git version) | 51240263217 |
| pe-hang | hanging python test: job and step timeout, composite cleanup, outputs/env/path of the stopped step | comment on #741, else MATCH | 51239140343, 51239140446 |
| pe-min-bgkill2 | background process after a timeout | comment on #741 | 51241651124 |
| pe-rel | release notes with simple-git; permissions levels | findings 3 and 4 | 51239147497 |
| pe-min-simplegit | GIT_CONFIG_COUNT | finding 3 | 51240275163 |
| pe-min-pushurl | push URL | finding 4 | 51239784135 |
| pe-perm | forms of `git push --dry-run` under contents: read | finding 5, comment on #812; exit codes of lci are an env gap | 51240257539 |
| pe-min-owncred | SSH key, workflow-level GH_TOKEN | finding 5 | 51242375800, 51242375852 |
| pe-min-pushcase | other URL spellings | comment on #812 | 51242385462 |
| pe-min-ghword | the word gh in text | finding 6 | 51242379964 |
| pe-creds | v5/v6/v7 persisted credentials: submodule, worktree, second and third checkout | finding 7, else MATCH | 51241519037 |
| pe-min-subcred | credentials in a submodule | finding 7 | 51242529441 |
| pe-min-anntag | annotated tag (branch push on GitHub) | finding 2 (local tag) | 51239760508 |
| pe-anntag-gh | GitHub evidence for finding 2 (its lci leg means nothing) | - | 51239767864 |

## Checked and matching

- `cache-mode`: `${{ 'read' }}` runs; other expressions, `${{ matrix.m }}`, `READ`, `''`, null, an unknown value and the key `Cache-Mode` are refused on both sides.
  `ACTIONS_CACHE_MODE` is `write` by default for a node action and not set for a `run:` step. `lookup-only`, `fail-on-cache-miss`, restore keys and saves match under the 4 modes.
- One workspace path for artifact jobs, also when the download is in a called workflow. No state of the spoiled clone reaches the next job.
- Job timeout: `continue-on-error`, `failure()`, `cancelled()`, `always()`, outputs, `GITHUB_ENV`, `GITHUB_PATH` and job outputs of the stopped step; inner steps of a composite action;
  a step timeout on a composite action (inner `always()` steps do not run, on both sides); `needs.*.result` is `cancelled`.
- Checkout v6 `includeIf` keys, worktree, second `path:`, `persist-credentials: false` after a persisted checkout.

## Ruled out

- `git push --dry-run` passes in lci on this host: the network proxy of the host adds credentials for github.com. Only the URL, the calls of ssh and the local server test count.
- `.git/branches`: made by git 2.43 of the host, not by the git of the runner.
- Default `cache-mode` for low-trust events: ADR 0173.

## Not verified

- A real push of an annotated tag in this round: the git proxy refuses tag pushes (403). Finding 2 uses an older real tag run and the released action code.
- `EndBug/add-and-commit@v11` in a `contents: read` job was not run (source only).
- The text of the startup_failure annotation (the web page is not reachable from this host).
- `lci push` with the gaps of findings 5 and 6 (rules of the round): from ADR 0189. Windows, `--hosted`, job containers.

## Auxiliary refs to delete

Branch deletion is refused by the git proxy of this host, so these stay: `fx/pe-min-gitcount` (broken on both sides), `fx/pe-min-bgkill`, `fx/pe-min-sshpush`
(replaced by `pe-min-bgkill2` and `pe-min-owncred`). No tag was pushed.

Tools: `pe_pub.py` (gitlinks), `pe_side.py` (jobs side by side), `pe_ann.py` (runs and annotations), `pe_mkissues.py` (writes this file).
