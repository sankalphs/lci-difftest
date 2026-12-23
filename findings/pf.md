# PF: where a registered secret can surface, lci main e0abca6

Linux only (Ubuntu 24.04 host). Dummy values only. Expected values are measured on GitHub where it has the same sink; for a sink that only lci has, a masked value must not be readable.

## 1. (Linux) Secret leak: the value of a step variable `DOCKER_*`, `HTTP(S)_PROXY` or `ALL_PROXY` is on the command line of `docker exec` / `docker run`, readable with `ps` by every local user; GitHub passes the name only

- Key pf1. OS: linux.
- Duplicate check: none found (searched for docker, command line, ps, /proc, DOCKER_).

Minimal workflow (fixture `pf-min-dockerps`, dummy values only):

```yaml
on: push
jobs:
  container:                        # docker exec: --pid=host lets the step see the docker CLI of the runner
    runs-on: ubuntu-latest
    container: {image: "alpine:3.20", options: --pid=host}
    steps:
      - env:                        # dummy values
          DOCKER_PASSWORD: dummy-registry-pw
          HTTPS_PROXY: http://ci:dummy-proxy-pw@proxy.invalid:3128
          NPM_TOKEN: dummy-npm-token
        run: |
          args=$(cat /proc/[0-9]*/cmdline 2>/dev/null | tr '\0' '\n' | grep -E '^(DOCKER_PASSWORD|HTTPS_PROXY|NPM_TOKEN)(=dummy-|=http://ci:dummy-|$)' | sort -u) || true
          for k in DOCKER_PASSWORD HTTPS_PROXY NPM_TOKEN; do
            if echo "$args" | grep -q "^$k="; then echo "DIFF::exec_$k=value on the command line"
            elif echo "$args" | grep -q "^$k$"; then echo "DIFF::exec_$k=name only"
            else echo "DIFF::exec_$k=not seen"; fi
          done
  action:                           # docker run of a docker step
    runs-on: ubuntu-latest
    steps:
      - id: watch
        background: true
        run: |
          for i in $(seq 100); do
            cat /proc/[0-9]*/cmdline 2>/dev/null | tr '\0' '\n' | grep -E '^DOCKER_TOKEN(=dummy-|$)' >> "$RUNNER_TEMP/args" || true
            sleep 0.1
          done
      - uses: docker://alpine:3.20
        with: {args: sleep 5}
        env: {DOCKER_TOKEN: dummy-hub-token}
      - wait: [watch]
      - run: echo "DIFF::run_DOCKER_TOKEN=$(sort -u "$RUNNER_TEMP/args" | grep -q = && echo value on the command line || echo name only)"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51277213190. All three variables of the job-container step, and `DOCKER_TOKEN` of the docker step, are `name only`: the runner starts `docker exec -e DOCKER_PASSWORD ...` and `docker run -e DOCKER_TOKEN ...` and gives the values in the environment of the docker CLI.

**Actual (lci):** `exec_DOCKER_PASSWORD`, `exec_HTTPS_PROXY` and `run_DOCKER_TOKEN` are `value on the command line`; `NPM_TOKEN` is `name only`.

**Who can read it, where:** every user of the machine, with `ps -ef` or `/proc/<pid>/cmdline`, for as long as the step runs; also process accounting and monitoring agents that keep command lines. `DOCKER_PASSWORD`, `DOCKER_TOKEN` and `DOCKER_AUTH_CONFIG` are usual names for registry secrets, and a proxy URL often has `user:password@`. The log and result.json of lci stay masked. Rating: medium on a shared host, low on a single-user one.

**Likely cause:** `internal/executor/docker.go:cliEnvKey` (all of `DOCKER_*`, the proxy variables, `PATH`, `HOME`, `SSH_AUTH_SOCK`), used by `envFlagsFor` (exec, docker steps and actions) and `containerArgs` (job container, services). The comment there gives a good reason: these values must not change the docker CLI that lci itself starts. Suggested: `--env-file` with a 0600 file for these names (a value with a line break needs another way), and a list of the names that the CLI does read in place of all of `DOCKER_*`: `DOCKER_PASSWORD` and `DOCKER_TOKEN` can go the normal way. The comment of `containerArgs` says that the runner passes all variables as `KEY=VALUE`; for exec and docker steps the run above shows the name only. `container.env` (docker create) was not measured.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pf-min-dockerps   # pushes fx/pf-min-dockerps, runs lci, compares
# or by hand
git clone -q -b fx/pf-min-dockerps https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pf-min-dockerps
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same for the `container` job (it cannot load the `action` job, which uses `background:`), so this is not "(main only)". The step needs docker on the host.

## 2. (main only) `secrets: inherit` to a workflow with a `required: true` secret gives a false gap `vars:<SECRET>` ("var-not-set"): parity is incomplete and `--require-parity` exits 4

- Key pf2. OS: linux.
- Duplicate check: none found. #677 (closed) is the same false gap for `github.token` only; #131 (closed) added the required secrets of an inherit call.

Minimal workflow (fixture `pf-min-varsgap`, dummy values only):

```yaml
# w.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/mid.yml
    secrets: {DEPLOY_KEY: dummy-key-1}
# mid.yml
on:
  workflow_call:
    secrets: {DEPLOY_KEY: {required: true}}
jobs:
  mid:
    uses: ./.github/workflows/callee.yml
    secrets: inherit
# callee.yml
on:
  workflow_call:
    secrets: {DEPLOY_KEY: {required: true}}
jobs:
  build:
    runs-on: ubuntu-latest
    env: {K: "${{ secrets.DEPLOY_KEY }}"}
    steps:
      - run: echo "DIFF::len=${#K}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51277219724: green, `len=11`. No file reads a `vars.*` value, so there is nothing that lci could not reproduce.

**Actual (lci):** the run is green with the right value, but `result.gaps` has `{"id":"vars:DEPLOY_KEY","kind":"vars","job":"w.yml/call/mid/build","reason":"unsupported:var-not-set"}` (and one for `w.yml/call/mid`), and `parity.status` is `incomplete`. `lci run --require-parity` exits 4.

The fixture has a nested call only because it needs no repository secret. The usual form does the same, checked in lci with a secret from `--secret-file`: one caller with `secrets: inherit`, one callee with `secrets: {DEPLOY_KEY: {required: true}}`: gap `vars:DEPLOY_KEY`, `--require-parity` exit 4, although the secret is given. The hint sends the user to a repository variable with the name of a secret.

**Likely cause:** `internal/runner/secrets.go:contextReads`: the loop over `c.Required` under `if c.Inherit` adds the names of the required *secrets* also when `ctx` is `"vars"`. It needs `ctx == "secrets"`.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pf-min-varsgap   # pushes fx/pf-min-varsgap, runs lci, compares
# or by hand
git clone -q -b fx/pf-min-varsgap https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pf-min-varsgap
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 gives no gap and `--require-parity` exits 0: main only.

## 3. (main only) A called job that does not read a passed secret loses its job outputs that hold a line of it: a JSON key secret (`{` is a line) drops a JSON `matrix` output and the run fails; GitHub keeps it

- Key pf3. OS: linux.
- Duplicate check: none found for called jobs. #176 (closed) made this right for jobs that are not called; #175 (closed) added the secrets of the call to the masks; #826 (closed) is about the outputs of the workflow, not of the job.

Minimal workflow (fixture `pf-min-callout`, dummy values only):

```yaml
# w.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/callee.yml
    secrets:                        # dummy key; a real caller has ${{ secrets.GCP_KEY }}
      gcp_key: |
        {
          "private_key_id": "dummy-0123"
        }
# callee.yml
on:
  workflow_call:
    secrets: {gcp_key: {required: true}}
jobs:
  plan:                             # does not read the secret
    runs-on: ubuntu-latest
    outputs: {matrix: "${{ steps.m.outputs.matrix }}"}
    steps:
      - id: m
        run: echo 'matrix={"py":["3.12","3.13"]}' >> "$GITHUB_OUTPUT"
  test:
    needs: plan
    runs-on: ubuntu-latest
    strategy: {matrix: "${{ fromJSON(needs.plan.outputs.matrix) }}"}
    steps:
      - run: echo "DIFF::py=${{ matrix.py }}"
  deploy:                           # reads it
    needs: test
    runs-on: ubuntu-latest
    env: {KEY: "${{ secrets.gcp_key }}"}
    steps:
      - run: echo "DIFF::len=${#KEY}"
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51277228418: `plan` does not read `gcp_key`, so its runner does not get it: the `matrix` output passes, `test (3.12)` and `test (3.13)` run, `deploy` runs (`len=37`). The same with `secrets: inherit` in a nested call: https://github.com/sankalphs/lci-difftest/actions/runs/51276771538 (`pf-sinks`, `call.yml`).

**Actual (lci):** warning "Skip output 'matrix' since it may contain secret.", `test` fails because the matrix is empty, `deploy` is skipped, exit 1. False red. Every multi-line JSON secret (a GCP service account key) has the lines `{` and `}`, which are masks of their own, so each JSON output of each job of the called workflow is dropped.

**Likely cause:** `internal/runner/secrets.go:maskUnreadSecrets` returns at once for a job with `lr.j.Call != nil`. ADR 0034 says this on purpose ("a called job keeps every secret for both (#176)"), but the GitHub run shows that a called job gets only the secrets that it reads, as any other job. Suggested: set the values that the job does not read to log-only here too, with the names in the scope of the call (`contextReads` stops at a mapping, so it needs the reads of the called job by the names of its own `secrets` context).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pf-min-callout   # pushes fx/pf-min-callout, runs lci, compares
# or by hand
git clone -q -b fx/pf-min-callout https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pf-min-callout
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes the output and is green (it did not mask the secrets of a call at all, #175): main only.

## 4. (main only) (Linux) Another local user can read the secrets in RUNNER_TEMP: the step script with the expanded `${{ secrets.X }}`, the `GITHUB_ENV` file and, with `--isolate`, the token in `.git/config`; on GitHub this user gets "Permission denied"

- Key pf4. OS: linux.
- Duplicate check: #624 (closed, ADR 0164) made RUNNER_TEMP 0755. The measurement below is new: it shows that the reason given there does not hold. #802 (closed) is about the token that stays after the run.

Minimal workflow (fixture `pf-min-tempread`, dummy values only):

```yaml
# w.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/c.yml
    secrets: {key: dummy-deploy-key}
# c.yml
on:
  workflow_call:
    secrets: {key: {required: true}}
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5       # persists the token in .git/config
      - run: |
          true --key "${{ secrets.key }}"                       # this text is in RUNNER_TEMP/<uuid>.sh
          echo "KEY=${{ secrets.key }}" >> "$GITHUB_ENV"
          other() { sudo -n -u nobody grep -c "$1" "$2" 2>&1 | sed 's/.*: //' || true; }   # an unprivileged local user
          sudo -n -u nobody true && echo "DIFF::sudo=ok"
          echo "DIFF::script=$(other dummy-deploy-key "$0")"
          echo "DIFF::env_file=$(other dummy-deploy-key "$GITHUB_ENV")"
          echo "DIFF::git_config=$(other 'extraheader = AUTHORIZATION' "$GITHUB_WORKSPACE/.git/config")"
          p=$RUNNER_TEMP; while [ "$p" != / ]; do echo "mode $(stat -c '%a %U' "$p") $p"; p=$(dirname "$p"); done
```

lci arguments of the fixture: `--isolate --secret-file s.env` (`GITHUB_TOKEN=dummy-token`). `pf-min-scriptmode` is the same without checkout and `--isolate`.

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51277657463: `script`, `env_file` and `git_config` are all `Permission denied` for the user `nobody`. `_temp` and `/home/runner/work` are 0755, but `/home/runner` is **0750**, so no other user gets in. (`pf-min-scriptmode`: https://github.com/sankalphs/lci-difftest/actions/runs/51277457401, 0 and 0.)

**Actual (lci):** `script=4`, `env_file=1`, `git_config=1`: `nobody` reads the values. The path is `/tmp` (1777), `lci-temp-<n>` (0755), `<uuid>.sh` (0644) and `_runner_file_commands/set_env_*` (0644); for the workspace `/tmp/lci-slots/<key>/w/<name>` (0755).

**Who can read it, where:**

- Every local user or daemon account, below the temp directory with a fixed name (`/tmp/lci-temp-0`), while the job runs. A secret in the text of a `run:` step, in `GITHUB_ENV`, `GITHUB_OUTPUT` and `GITHUB_STATE`, and what steps write there themselves.
- After a crash or SIGKILL of lci the files stay until a later run takes the same slot (checked). `/tmp/lci-tmp-<random>` and `/tmp/lci-cache-<random>` are not removed by the next run at all; the first is 1777 with the files of the tools, the second is 0700.
- With `--isolate` the slot is kept after every normal run: a `.env` that a step wrote from a secret stays readable for all users (`pf-min-slotleft`, https://github.com/sankalphs/lci-difftest/actions/runs/51278175226: GitHub `Permission denied`, lci `1`, and still there after the run).
- Rating: medium on a shared host, low on a single-user one. result.json, `last/*.json` and the cache index are 0600, and the logs are masked: these are good.

**Likely cause:** `internal/executor/local.go:Prepare` (chmod 0755 of RUNNER_TEMP) and `internal/executor/slot.go`. ADR 0164 took the mode of `_temp` but not the one of `/home/runner`. Its example (`sudo -u postgres psql -f "$RUNNER_TEMP/init.sql"`) fails on GitHub for a user who is not in the group of the runner. Suggested: keep 0755 for the directory itself (`stat` as on GitHub, containers that run as another user see it through the mount) and put it below a parent with 0700 or 0750, for the slots too.

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pf-min-tempread   # pushes fx/pf-min-tempread, runs lci, compares
# or by hand
git clone -q -b fx/pf-min-tempread https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pf-min-tempread
lci run --json --os-policy strict --no-cache --isolate --secret-file s.env
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 (RUNNER_TEMP 0700) gives `Permission denied` for `script` and `env_file`: main only. `git_config` and `.env` in an isolated workspace were readable there too. The fixture needs `sudo -u nobody`.

## 5. (main only) (low) A job output with the `\u00e9` form of a masked non-ASCII value (Python `json.dumps`) is dropped and masked; GitHub passes it

- Key pf5. OS: linux.
- Duplicate check: none found. #345 (closed) added the Go-quoted forms for the error texts of lci.

Minimal workflow (fixture `pf-min-asciidrop`, dummy values only):

```yaml
on: push
jobs:
  a:
    runs-on: ubuntu-latest
    outputs: {cfg: "${{ steps.s.outputs.cfg }}", cfg2: "${{ steps.s.outputs.cfg2 }}"}
    steps:
      - id: s
        shell: python
        run: |
          import json, os
          print('::add-mask::José')          # dummy value
          with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as f:
              f.write('cfg=' + json.dumps({'by': 'José'}) + '\n')                      # {"by": "Jos\u00e9"}
              f.write('cfg2=' + json.dumps({'by': 'José'}, ensure_ascii=False) + '\n')  # control
  b:
    needs: a
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::by=${{ fromJSON(needs.a.outputs.cfg).by == 'José' }}"
      - run: echo "DIFF::cfg2=[${{ needs.a.outputs.cfg2 }}]"
        if: always()
```

**Expected (GitHub):** https://github.com/sankalphs/lci-difftest/actions/runs/51277236530: `cfg` passes, `by=true`; `cfg2` (the raw value) is dropped. The encoders of the runner have the JSON form with the raw letter, not the ASCII one. In the log GitHub prints `Jos\u00e9` too (https://github.com/sankalphs/lci-difftest/actions/runs/51276771564, `pf-sinks`, `enc.yml`).

**Actual (lci):** `cfg` is dropped as well, and the `fromJSON` in `b` fails: false red.

**Likely cause:** `internal/runner/mask_quote.go:quotedForms` adds the `strconv.QuoteToASCII` forms, and `holdsSecret` (`internal/runner/output.go`) uses them for the job outputs. To mask more in the log and in the error texts is right for lci; only the check of the outputs should use the forms of the runner alone (as `setLogOnly` does for unread secrets).

**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all pf-min-asciidrop   # pushes fx/pf-min-asciidrop, runs lci, compares
# or by hand
git clone -q -b fx/pf-min-asciidrop https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/pf-min-asciidrop
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 passes the output: main only.

## 6. (low) `lci run --secret NAME=value` prints the value: `error.message` and `error.details.name` hold the full argument

- Key pf6. OS: linux.
- Duplicate check: none found. #446 (closed) is about `--secret NAME` in the environment of the steps.

No fixture: this is the command line of lci only, with no counterpart on GitHub. `NAME=value` is the syntax of `act -s NAME=value`, so it is an easy mistake.

```sh
lci run --json --secret NPM_TOKEN=dummy-value-77   # in any repository with a workflow
```

**Expected:** an error that names the flag and the part before `=` only, with a hint: `--secret` takes names, set the variable in the environment. A bad line of a secret file already gives no value in its error.

**Actual (lci):**

```json
{"code":"usage.flag_value","message":"--secret: \"NPM_TOKEN=dummy-value-77\" is not a secret name (letters, digits and _)","hint":"lci help --json","details":{"flag":"--secret","name":"NPM_TOKEN=dummy-value-77"}}
```

Without `--json` the same text is on stderr.

**Who can read it, where:** the reader of stdout or stderr: an agent transcript, or the log of a script or CI job that calls lci. The value is in the shell history and in `ps` for a moment already, so the rating is low.

**Likely cause:** `internal/config/secrets.go:GatherSecrets` (`%q` of `name`, and `WithDetail("name", name)`).

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".

## Comment for an existing issue

- `findings/pf_c203.md` for #203: the "Skip output" warnings of a job are not cut at 10.

## Fixtures run

| Fixture | GitHub runs | Result |
|---|---|---|
| `pf-sinks` | https://github.com/sankalphs/lci-difftest/actions/runs/51276771564 (`enc`), https://github.com/sankalphs/lci-difftest/actions/runs/51276771810 (`reg`), https://github.com/sankalphs/lci-difftest/actions/runs/51276771538 (`call`) | broad probe; differences are pf3, pf5, #203 |
| `pf-min-dockerps` | https://github.com/sankalphs/lci-difftest/actions/runs/51277213190 | pf1 |
| `pf-min-varsgap` | https://github.com/sankalphs/lci-difftest/actions/runs/51277219724 | pf2 |
| `pf-min-callout` | https://github.com/sankalphs/lci-difftest/actions/runs/51277228418 | pf3 |
| `pf-min-tempread` | https://github.com/sankalphs/lci-difftest/actions/runs/51277657463 | pf4 |
| `pf-min-scriptmode` | https://github.com/sankalphs/lci-difftest/actions/runs/51277457401 | pf4, without `--isolate` |
| `pf-min-slotleft` | https://github.com/sankalphs/lci-difftest/actions/runs/51278175226 | pf4, what stays after the run |
| `pf-min-asciidrop` | https://github.com/sankalphs/lci-difftest/actions/runs/51277236530 | pf5 |
| `pf-min-callerr` | https://github.com/sankalphs/lci-difftest/actions/runs/51277942376, https://github.com/sankalphs/lci-difftest/actions/runs/51277942256 | same as GitHub, see below |

## Same as GitHub

- Job outputs dropped for the raw value, base64 (three shifts), base64url, JSON, URI, XML, SQL and cmd quoting, trimmed quotes, the parts around `&`, a line of a multi-line value. Passed on both: lower-case URI, hex, upper case. The log, the summary and the annotations mask the same forms (except pf5).
- Masks registered from composite, docker and node actions (main and post), a background step, stderr, a failed step; with trailing blanks or CR; a value of one character; a late mask. `pre:` of a local action does not run on either.
- `pf-min-callerr`: a nested call with `secrets: {x: ${{ fromJSON(secrets.y) }}}` whose value is not JSON (or a bad `format()` template) shows the first word (or all) of the value in the error. GitHub shows the same text in its annotation. lci prints it in `error`, `failures[].error` and result.json. **Not verified:** the case with a real repository secret on GitHub (no secret may be created), where the server could mask it. In lci the value of a `--secret-file` secret is shown in this way at the first call level too; 5b2d0a9 has another `fromJSON` message, without the value.

## Sinks of lci only, no leak found

`--json`, `--events`, stderr, text mode, `lci logs`, result.json and `last/*.json` (0600), error texts of the shims (checkout, setup-node, setup-python, setup-go, setup-java, cache, upload-artifact), problem matcher results (message, file), step names, a crash of a node action, the command lines of host steps and of the shims (`ps`), the base64 form of the token in `.git/config` when a step prints it. The key of `actions/cache` is raw in `actions-cache/index.json` (0600).

## Not verified

- Real repository, environment and organization secrets on GitHub: literals passed by a call and `::add-mask::` were used in their place.
- A secret with `//` in a path input: lci cleans the path to `/` in its error text, so the mask does not match. GitHub was not measured.
- An unreachable registry login: the proxy refused the made-up host.

## Filing (orchestrator)
- pf1-pf6 are #1052-#1057, comment on #203. All repeated, pf4 with `--isolate --secret-file s.env` and pf6 by hand.
- Open question, not filed: `pf-min-callerr` (a call `secrets:` expression that fails shows the value on both sides; a real repository secret could not be tested on GitHub).
