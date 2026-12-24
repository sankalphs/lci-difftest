#!/usr/bin/env python3
"""Writes findings/issues-ms.json and findings/ms_c976.md."""
import json, os
F = os.environ['ROOT'] + '/findings/'; X = os.environ['ROOT'] + '/fixtures/'
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
RUNS = dict(term='51507674027', nopersist='51507678695', ghtoken='51507686718', localimage='51507692437', localtag='51507698669',
            filemode='51507660973', nocheckout='51507647347', ignoredfile='51507655445', warnmissing='51508103501', warnfalse='51508108727')
SAME = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same, so this is not "(main only)".\n'
def wf(n): return '```yaml\n' + open(X + f'ms-min-{n}/.github/workflows/w.yml').read().replace('    timeout-minutes: 5\n', '') + '```'
def clone(n, *lines, env=''):
    return ('**Repro**\n\n```sh\n' + f'git clone -q --single-branch -b fx/ms-min-{n} https://github.com/sankalphs/lci-difftest.git r && cd r\n' + '\n'.join(lines) + '\n```\n')
def head(n, extra=''): return f'Minimal workflow (fixture `ms-min-{n}`{extra}):\n\n{wf(n)}\n\n'
I = []
def add(k, n, title, body): I.append(dict(key=k, fx='ms-min-' + n, title=title, body=body, label='bug'))

add('ms1', 'term', "`TERM` of the user's terminal reaches the steps, also with --isolate and --hosted: `tput` passes, GitHub fails with \"tput: No value for $TERM\"; the same commit is green in a terminal and red from an agent (false green)",
 head('term', '; `ci/test.sh` has `set -euo pipefail` and `bold=$(tput bold)`') +
 f'''**Expected (GitHub):** {RUN}{RUNS['term']}: `width` and `script` fail with `tput: No value for $TERM and no -T specified`, exit code 2. `value` prints `term=None`: a runner has no `TERM`.

**Actual (lci started in a terminal, `TERM=xterm-256color`):** exit 0, all jobs pass, no warning, no gap, parity `complete`. The default mode, `--isolate` and `--hosted` give the same.

| lci started with | `width`, `script` |
|---|---|
| `TERM=xterm-256color` (a terminal) | **success** |
| no `TERM` (cron, some agents and hooks) | failure, as GitHub |

Scripts that print colours with `tput` are common, and `set -e` with `x=$(tput bold)` ends them on GitHub. All users who start lci by hand have `TERM`, so lci never shows this mistake to them.

**Design:** ADR 0032 puts the host environment below the environment of the workflow, and #1098 asks for a warning about variables such as `DATABASE_URL`. `TERM` is another case: the user did not set it for his project, it describes the terminal, and the steps have no terminal (their output is a pipe). So lci can leave it out for `run:` steps and actions, at least with `--hosted`, without a loss for host tools.

**Likely cause:** `internal/executor/local.go`: the steps get `os.Environ()` with `TERM` in it.

''' + clone('term', 'TERM=xterm-256color lci run --json --no-cache --hosted; echo "exit $?"   # exit 0; the same without --hosted and with --isolate', 'env -u TERM lci run --json --no-cache --hosted; echo "exit $?"           # exit 1, as GitHub') + '\n' + SAME)

def files(*a): return ''
add('ms2', 'nopersist', "A step that has no token on GitHub is green with the user's own login and leaves no gap: `gh` without `GH_TOKEN` in a job without `permissions:`, and `git push` after `persist-credentials: false`, also with --isolate and --hosted (false green)",
 head('nopersist') + f'Second workflow (fixture `ms-min-ghtoken`):\n\n{wf("ghtoken")}\n\n' +
 f'''**Expected (GitHub):** all five jobs fail.

- {RUN}{RUNS['nopersist']}: `push` and `login` fail with `fatal: could not read Username for 'https://github.com'`, exit code 128.
- {RUN}{RUNS['ghtoken']}: `status` and `perm` fail with `no oauth token found for github.com`, `api` with `gh: To use GitHub CLI in a GitHub Actions workflow, set the GH_TOKEN environment variable`, exit code 4.

**Actual (lci), for a user with a git credential helper and a `gh` login (dummy values here):**

| Job | GitHub | lci, all modes | gap |
|---|---|---|---|
| `nopersist` / `push` | failure | **success** | none |
| `nopersist` / `login` | failure | **success** | none |
| `ghtoken` / `status` | failure | **success** | none |
| `ghtoken` / `perm` (`permissions: contents: read`) | failure | success | `token:w.yml/perm`, `unsupported:gh-host-login` |

The last row is #812 / ADR 0189 and is right. The other rows have parity `complete`, so `lci push` posts a green status. `api` reaches the server only with a real login, so it is not in the table.

**Design:** steps keep the host credentials on purpose (ADR 0139). ADR 0189 leaves a job without `permissions:` alone, because lci does not know the default permissions of the repository. That reason does not hold here: these steps have no token at all, so they fail with every permission setting:

- `gh` reads only `GH_TOKEN` / `GITHUB_TOKEN`. When neither is in the env of the workflow, the job or the step, and no step writes one, GitHub always fails. This is the most common mistake with `gh` in a workflow.
- `persist-credentials: false` (which linters such as zizmor ask for) and a later `git push` to `origin`.

**Likely cause:** `internal/runner/jobtoken.go:ghLogin` returns false when `j.Contents == ""`. Fix idea: give the same `token:` gap when no `GH_TOKEN` / `GITHUB_TOKEN` is set for a step that calls `gh`; for `git push` use the refusal of ADR 0189 (`pushRefusalConfig`) when each checkout before it has `persist-credentials: false` and the job names no token of its own.

''' + clone('nopersist', 'export HOME=$(mktemp -d)      # a user with a credential helper', "git config --global credential.helper '!f() { echo username=dev; echo password=dummy; }; f'", 'lci run --json --no-cache --job login; echo "exit $?"             # exit 0, also with --isolate and --hosted', 'cd .. && git clone -q --single-branch -b fx/ms-min-ghtoken https://github.com/sankalphs/lci-difftest.git g && cd g', 'mkdir -p ~/.config/gh', "printf 'github.com:\\n    user: dev\\n    oauth_token: dummy-not-a-token\\n    git_protocol: https\\n' > ~/.config/gh/hosts.yml", 'lci run --json --no-cache --job status,perm; echo "exit $?" # exit 0, a gap only for perm; also with --isolate and --hosted') +
 '\n`git push --dry-run` of job `push` needs a real login of the user, so the repro uses `git credential fill`, which asks the same helpers.\n\n' +
 '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (and has no gap for `perm`), so this is not "(main only)".\n')

add('ms3', 'localimage', "(enhancement) An image that exists only on this machine (`docker build -t app:dev .`) passes in `container:`, `services:` and `docker://` without a word, also with --isolate; GitHub fails with \"pull access denied\" (false green)",
 head('localimage') +
 f'''**Expected (GitHub):** {RUN}{RUNS['localimage']}: all four jobs fail: `pull access denied for ms-app, repository does not exist or may require 'docker login'`.

**Actual (lci), after `docker build -t ms-app:dev .` by hand:**

| Job | GitHub | default | `--isolate` | `--hosted` |
|---|---|---|---|---|
| `job` (`container:`) | failure | **success** | **success** | failure |
| `service` | failure | **success** | **success** | failure |
| `step` (`docker://`) | failure | **success** | **success** | **success** (#1022) |
| `run` (`docker run` in a script) | failure | **success** | **success** | **success** |

No warning, no gap, parity `complete`. `lci push` isolates and does not use `--hosted`, so the push guard is green too.

**When it happens:** the image of the development compose file is used in the workflow, but nobody pushed it, or the name has a typo that matches a local tag.

**Design:** without `--hosted`, lci takes a local copy of an image on purpose (`internal/executor/docker.go:pullArgs`). This is not about an old copy of a registry image (#1022) or a private image (#1165): this image was never in a registry. Docker knows it without the network. Checked with Docker 29.10 (containerd image store): `docker image inspect` gives `Identity.Build` for the built image and `Identity.Pull` with the repository for `busybox:1.36`. `RepoDigests` is no sign there: the built image has one too. With the classic image store of older versions a built image should have no `RepoDigests` (not tested here). An image that a step of the job builds must stay allowed.

Fix idea: a warning `image ms-app:dev was built on this machine and was never pulled or pushed; GitHub cannot pull it` for `container:`, `services:` and `docker://` when the image was there before the run and was only built.

''' + clone('localimage', "printf 'FROM busybox:1.36\\nCMD [\"true\"]\\n' | docker build -q -t ms-app:dev -", 'lci run --json --no-cache; echo "exit $?"             # exit 0', 'lci run --json --no-cache --isolate; echo "exit $?"   # exit 0', 'lci run --json --no-cache --hosted; echo "exit $?"    # exit 1: only job and service', 'docker rmi ms-app:dev') + '\n' + SAME)

add('ms4', 'nocheckout', "(enhancement) Default mode: a job without `actions/checkout`, or with the checkout after the first use, sees the whole repository and is green with no warning; GitHub fails with \"Did you forget to run actions/checkout\" (false green)",
 head('nocheckout', '; `test.sh` and the action are in the repository') +
 f'''**Expected (GitHub):** {RUN}{RUNS['nocheckout']}: all three jobs fail. `test` and `late`: `sh: 0: cannot open test.sh: No such file`; `action`: `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under ... Did you forget to run actions/checkout before running your local action?`

**Actual (lci run):** exit 0, three jobs pass, no warning, no gap, parity `complete`. `--isolate` and `--hosted` fail all three as GitHub does.

**Design:** the default mode uses the work tree of the user (ADR 0030; README "One working tree for all jobs"). The README names files that one job leaves for the next, not a job that never made a checkout. `lci push` isolates and finds it, but the user who runs `lci run` while he writes the workflow does not see one of the most common beginner mistakes. lci already gives warnings for the other effects of the shared tree that the text of the workflow shows (shallow history, git identity: `internal/cli/gitwarn.go`).

The check is cheap and needs only the workflow text and `git ls-files`: for a job that runs, in the default mode, before its first `actions/checkout` step:

- a step `uses: ./...` is always wrong (GitHub fails in each case, unless an earlier step makes the folder);
- a `run:` step that names a tracked file (`sh test.sh`, `./build.sh`, `make` with a tracked `Makefile`); `internal/cli/parity.go` has the functions that find paths in a script (`pathTokens`, `dotSlashPaths`).

A job with its own `git clone`, `gh repo clone` or another checkout action must stay without a warning.

''' + clone('nocheckout', 'lci run --json --no-cache; echo "exit $?"             # exit 0', 'lci run --json --no-cache --isolate; echo "exit $?"   # exit 1, as GitHub') + '\n' + SAME)

add('ms5', 'ignoredfile', "(enhancement) Default mode: a git-ignored file that the workflow names itself (`node-version-file: .nvmrc`, the lock file of `cache: npm`) is read from the user's work tree and passes with no warning; GitHub fails with \"does not exist\" (false green)",
 head('ignoredfile', '; `.gitignore` has `.nvmrc`, `package-lock.json` and `config.local.json`') +
 f'''**Expected (GitHub):** {RUN}{RUNS['ignoredfile']}: all jobs fail. `version`: `The specified node version file at: ... .nvmrc does not exist`; `lock`: `Dependencies lock file is not found in ...`; `config`: `Cannot find module './config.local.json'`.

**Actual (lci run), with the three ignored files on the disk of the user:** exit 0, all jobs pass, no warning, no gap; `git status` is clean. `--isolate` and `--hosted` fail all three as GitHub does.

**Design:** a `run:` step can read ignored files in the shared work tree (README, ADR 0030), so job `config` is here only for comparison. The other two are files that lci itself opens for a shimmed action, and no commit has them. For an ignored `action.yml` lci already fails "also in the shared workspace" (#374, ADR 0141), and #1311 asks the same for `runs.main` of a local action. #1311 does not cover the inputs of the setup and cache shims:

- `node-version-file`, `python-version-file`, `go-version-file`, `java-version-file`, `global-json-file`;
- the lock file that `cache:` looks for, and `cache-dependency-path`;
- `hashFiles('...')` whose only match is an ignored file gives a key here and `''` on GitHub.

Fix idea: in the default mode ask `git check-ignore` for the files that a shim opened, and add a warning: `.nvmrc is ignored by git, so GitHub does not have it`. An ignored file that an earlier step of the job wrote must stay allowed.

''' + clone('ignoredfile', "echo 22 > .nvmrc; echo '{}' > config.local.json", 'npm install --package-lock-only --no-audit --no-fund', 'git status --short                                    # empty', 'lci run --json --no-cache; echo "exit $?"             # exit 0', 'lci run --json --no-cache --isolate; echo "exit $?"   # exit 1, as GitHub') +
 '\n`hashFiles` was not part of this fixture.\n\n' + SAME)

add('ms6', 'filemode', "(enhancement) (Linux) `core.fileMode=false`: a script that git stores as 100644 passes in the default mode without the exec bit warning that Windows and WSL drives get; GitHub fails with \"Permission denied\" (false green)",
 head('filemode', '; `build.sh` and `entrypoint.sh` have mode 100644 in git') +
 f'''**Expected (GitHub):** {RUN}{RUNS['filemode']}: `script` fails with `./build.sh: Permission denied`, exit code 126; `docker-action` fails too (the entrypoint has no exec bit in the image).

**Actual (lci run), with `git config core.fileMode false` and `chmod +x` on both files:** exit 0, both jobs pass, no warning. `git status` is clean, so nothing tells the user. `--isolate` and `--hosted` fail both as GitHub does.

**When it happens:** `core.fileMode=false` is in the config of a clone made on Windows, on an SMB, exFAT or drvfs drive or in some dev containers, and it stays when the folder is used from Linux. Some people also set it globally to silence mode changes.

**Design:** the shared work tree is design (ADR 0030). But lci has a warning for exactly this mistake: `runs ./build.sh, but git stores build.sh without the exec bit (mode 100644)`. `internal/cli/parity.go:parityWarnings` returns early on Linux unless the work tree is on a Windows drive (#210, ADR 0140). The same check is right on every host where `git config core.fileMode` is false. With `core.fileMode=true` no check is needed: `git status` then shows the mode change.

The entrypoint of the docker action is not found by the check on any host, because it reads only `run:` steps.

''' + clone('filemode', 'git config core.fileMode false', 'chmod +x build.sh .github/actions/hello/entrypoint.sh', 'git status --short                                    # empty', 'lci run --json --no-cache; echo "exit $?"             # exit 0, no warning', 'lci run --json --no-cache --isolate; echo "exit $?"   # exit 1, as GitHub') + '\n' + SAME)

add('ms7', 'warnmissing', "Default mode: the \"reads git history\" warning does not know the base branch or tags: `git diff origin/main...HEAD`, `git show origin/main:file`, `git checkout main`, `git tag --list` after a shallow checkout pass unnoticed; GitHub fails (false green)",
 head('warnmissing') +
 f'''**Expected (GitHub):** {RUN}{RUNS['warnmissing']}: all seven jobs fail, for example `fatal: ambiguous argument 'origin/main...HEAD': unknown revision or path not in the working tree`. A default checkout has one commit of one branch and no tag.

**Actual (lci run, default mode) in the clone of a developer (with `origin/main`, `main` and a tag):** exit 0, all seven pass. Only `range` (`git log origin/main..HEAD`) gets the warning `reads git history (git log --oneline origin/main..), but actions/checkout fetches 1 commit without fetch-depth: 0`. `--isolate` fails all seven as GitHub does.

`git diff --name-only origin/main...HEAD` is the usual "what did this branch change" step. The text `git merge-base origin/main HEAD` does match the pattern of the warning, the diff with the same meaning does not.

**Design:** the full history in the default mode is documented (README "Full history and host git config", ADR 0040); this is only about the warning. #1147 is about tools that call git (setuptools-scm, git-cliff), #1154 about a false warning.

**Likely cause:** `internal/cli/gitwarn.go:historyRe` knows `HEAD~`, `HEAD^`, `git describe|rev-list|merge-base|shortlog` and `git log ..`. Missing:

- `git diff` (and `git log`, `git show`) with `A..B` or `A...B`;
- `origin/<name>` in a git command when `<name>` is not the pushed branch and no step fetches it;
- `git checkout|switch <default branch>`;
- `git tag -l|--list`, `git for-each-ref refs/tags` without `fetch-tags: true` or `fetch-depth: 0`.

A step that runs `git fetch origin main` first must stay without a warning (`unshallowRe` needs `--depth` or `--unshallow` today).

''' + clone('warnmissing', 'git update-ref refs/remotes/origin/main HEAD && git branch main && git tag v0.9.0   # what a developer has', 'lci run --json --no-cache; echo "exit $?"             # exit 0, one warning (range)', 'lci run --json --no-cache --isolate; echo "exit $?"   # exit 1: all seven, as GitHub') + '\n' + SAME)

add('ms8', 'warnfalse', "(low) False warnings \"reads git history\" and \"no step sets git user.name\": `HEAD^{tree}`, `git describe --always`, `git commit` in a comment or a string, `git config --replace-all user.name`, and an identity set by a local action",
 head('warnfalse', '; the local action runs `git config user.name ci && git config user.email ...`') +
 f'''**Expected (GitHub):** {RUN}{RUNS['warnfalse']}: all six jobs pass, with the default checkout and no other setting.

**Actual (lci run):** all six jobs pass, but each one has a warning that says GitHub is different or fails:

| Job | Text | Warning |
|---|---|---|
| `tree`, `abbrev` | `HEAD^{{tree}}`, `HEAD^{{commit}}` | `reads git history (HEAD^)`: the peel operator needs no parent |
| `always` | `git describe --always` | `reads git history (git describe)`: it falls back to the commit |
| `comment` | `# git commit ...` and `echo "... git commit -m x"` | `runs git commit ... the step fails there` |
| `replace-all` | `git config --replace-all user.name ci` | `no step sets git user.name and user.email ... the step fails there` |
| `action` | identity set in a composite action of the repository | the same |

With `--isolate` and `--hosted` the last three stay. (`always` can print another text on GitHub when the clone has tags, so a warning is useful there, but not one that asks for `fetch-depth: 0` in each case.)

An agent that follows the `Fix:` text changes a correct workflow, and users learn to skip the warnings that are right. #1154 has two other cases (`fetch-depth: 2`, `if: false`), #892 the same "word in a comment" problem for `gh`.

**Likely cause:** `internal/cli/gitwarn.go`: `historyRe` has `HEAD[~^]` without a look at `{{`; `identityRe` knows only `--global|local|system|worktree`; both read the raw script with comments and strings; `gitWarnings` does not read the steps of a local composite action.

''' + clone('warnfalse', 'lci run --json --no-cache             # 6 warnings, all jobs pass', 'lci run --json --no-cache --isolate   # 3 warnings; the same with --hosted') + '\n' + SAME)

for i in I:
    assert len(i['title']) <= 256, (i['key'], len(i['title']))
json.dump(I, open(F + 'issues-ms.json', 'w'), indent=1, ensure_ascii=False); open(F + 'issues-ms.json', 'a').write('\n')
open(F + 'ms_c976.md', 'w').write(f'''The same cause with tags, in the everyday form: the developer made the release tag and did not push it (`git push` does not push tags).

Minimal workflow (fixture `ms-min-localtag`):

{wf('localtag')}

**Expected (GitHub):** {RUN}{RUNS['localtag']}: both jobs fail (`fatal: No names found, cannot describe anything.`), because the tag is not on GitHub.

**Actual (lci), after `git tag ms-v1.0.0`:** both jobs pass in the default mode, with `--isolate` and with `--hosted`, with no warning. So `fetch-tags: true` with the default depth has the problem too, not only `fetch-depth: 0`. A release job then builds the version `ms-v1.0.0` here and stops on GitHub.

`remoteOnlySpecs` cannot repair this one: git keeps no record of the tags of the remote, so lci can know it only from `git ls-remote --tags origin` (one network call, only for a job that asks for tags). A warning "tag ms-v1.0.0 is at HEAD, but ls-remote does not have it" would be enough.

**Repro**

```sh
git clone -q --single-branch -b fx/ms-min-localtag https://github.com/sankalphs/lci-difftest.git r && cd r
git tag ms-v1.0.0
lci run --json --no-cache --isolate; echo "exit $?"   # exit 0; also without --isolate and with --hosted
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same.
''')
for i in I: print(i['key'], len(i['title']), len(i['body']))
