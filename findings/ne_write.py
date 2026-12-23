#!/usr/bin/env python3
"""Writes findings/ne.md and findings/issues-ne.json (child NE: the edit loop)."""
import json, os
H = os.path.dirname(os.path.abspath(__file__)); FX = os.path.join(H, '..', 'fixtures')
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04), git 2.43. '
SAME = V + '5b2d0a9 behaves the same, so this is not "(main only)".'
def wf(fx, f='ci.yml'): return '```yaml\n' + open(f'{FX}/{fx}/.github/workflows/{f}').read() + '```\n'
def clone(fx, d='r'): return (f'git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git {d} && cd {d}\n'
    f'git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\n')
F = []
def add(key, fx, title, body): F.append({'key': key, 'fx': fx, 'title': title, 'body': body.strip() + '\n', 'label': 'bug'})

add('ne1', 'ne-min-hookpush', '`lci hook install`: the pre-push hook tests the working tree, not the commits that git pushes: a push of a broken commit passes when the fix is not committed or when another branch is checked out (false green)', f'''
Minimal workflow (fixture `ne-min-hookpush`; the committed `a.txt` is `bad`):

{wf('ne-min-hookpush')}
**Expected (GitHub):** {RUN}51389619540: the pushed commit fails, `DIFF::a=bad`. The hook is there to stop this push (ADR 0051: "a human who runs plain `git push` should not push code that fails locally").

**Actual (lci):** the hook runs `lci run` in the current working tree. It reads the refs that git gives on stdin, but uses them only for the chained hook. No warning in these cases:

| state | `git push` | hook | what arrives |
|---|---|---|---|
| fix saved in `a.txt`, not committed | `git push origin HEAD` | `1/1 jobs passed` | `a.txt` = `bad` |
| branch `good` checked out, `main` is broken | `git push origin main` | `1/1 jobs passed` | `a.txt` = `bad` |
| branch with the broken commit checked out | `git push origin good` | failed, push blocked | nothing (false red) |

The first case is the usual one: fix the file, forget to commit it, push. `lci push` refuses a dirty tree and isolates, so only the plain `git push` has the gap.

**Likely cause:** `internal/hook/hook.go` `Script`: the last line is `exec "$pm" run`; `$input` (local ref, local sha, remote ref, remote sha) does not reach lci. The hook could refuse, or at least warn, when a pushed sha is not HEAD or when the tree is dirty.

**Repro**

```sh
{clone('ne-min-hookpush')}git init -q --bare ../r.git && git remote set-url --push origin "$PWD/../r.git"
lci hook install
echo good > a.txt                    # the fix, not committed
git push origin HEAD; echo "rc=$?"   # 1/1 jobs passed, rc=0
git show HEAD:a.txt                  # bad
git commit -qam fix && git push origin HEAD~1:refs/heads/old; git -C ../r.git show old:a.txt   # passes, bad
```

{SAME}''')

add('ne2', 'ne-min-hookpush', '`lci hook install`: the pre-push hook also runs, and blocks, pushes that start no workflow on GitHub: delete a branch, nothing to push, a branch without workflow files (gh-pages), and with a global `core.hooksPath` every other repository of the user', f'''
Fixture `ne-min-hookpush` (one workflow, `on: push`, that fails at HEAD).

**Expected (GitHub):** a deleted branch and a push of no new ref start no push run of `on: push`, and a branch without `.github/workflows` has nothing to run ({RUN}51389619540 is the only run of the fixture). So the hook has nothing to check and the push must go on.

**Actual (lci):**

| command | result with the hook |
|---|---|
| `git push origin :other` (delete), work tree red | all workflows run, push blocked, rc 1 |
| `git push origin main` with nothing to push, work tree red | all workflows run, rc 1 (without the hook: `Everything up-to-date`, rc 0) |
| `git push origin gh-pages` from a worktree with the site branch | `error: no workflow files in <path>/.github/workflows [config.no_workflows]`, push blocked, rc 1 |
| `git config --global core.hooksPath ~/ghooks`, then `lci hook install` in one repository | the hook goes to `~/ghooks/pre-push` with no word that it is global; every push in every other repository without workflows is blocked with `config.no_workflows`, and in the ones with workflows lci runs |

`git push --no-verify` is the only way out, and it also turns off the other hooks.

**Likely cause:** `internal/hook/hook.go` `Script` runs `lci run` always. An empty `$input` means "nothing to push", a local sha of only zeros means "delete". `Install` writes to `git rev-parse --git-path hooks` also when that folder is outside the repository; and a repository without workflows has nothing to test, so the hook should let the push go.

**Repro**

```sh
{clone('ne-min-hookpush')}git init -q --bare ../r.git && git remote set-url --push origin "$PWD/../r.git"
git push -q origin HEAD:other HEAD
lci hook install
git push origin :other; echo "rc=$?"     # runs the workflow, blocked
git push origin HEAD; echo "rc=$?"       # nothing to push, blocked
git worktree add -q --orphan -b gh-pages ../site && cd ../site
echo hi > index.html && git add -A && git commit -qm site
git push origin gh-pages; echo "rc=$?"   # no workflow files, blocked
# global hooks folder (use a private HOME)
git config --global core.hooksPath "$HOME/ghooks" && cd ../r && lci hook install
git init -q ../plain && cd ../plain && git commit -q --allow-empty -m x && git push ../r.git HEAD:refs/heads/p; echo "rc=$?"
```

{SAME}''')

add('ne3', 'ne-min-husky', '`lci hook install --chain` with husky 9: the pre-push hook of the user (`.husky/pre-push`) never runs again, without a message, and the next `npm ci` (also the one in the lci run) removes the lci hook', f'''
Minimal workflow (fixture `ne-min-husky`: `husky` 9.1.7 with `"prepare": "husky"`, and a `.husky/pre-push` that exits 1):

{wf('ne-min-husky')}
**Expected (GitHub):** {RUN}51387001736 (green; the workflow is only there so that the hook has something to run). On the machine of the user, ADR 0051 says of `--chain`: "keeps the hook and runs it first"; the push must stop with `husky pre-push: secret scan failed`, as before `lci hook install --chain`.

**Actual (lci):** husky 9 sets `core.hooksPath=.husky/_`, so `lci hook install` finds `.husky/_/pre-push`, refuses, and gives the hint `--chain`. With `--chain` two things go wrong:

1. **The hook of the user is off.** `--chain` renames `.husky/_/pre-push` to `pre-push.lci-chained`. The husky script finds the script of the user by its own file name: `n=$(basename "$0")`, `s=$(dirname "$(dirname "$0")")/$n`, `[ ! -f "$s" ] && exit 0`. It now looks for `.husky/pre-push.lci-chained`, does not find it, and exits 0. The push goes out, and lci says `installed ... (with the earlier hook pre-push.lci-chained)`.
2. **The hook of lci goes away.** `npm ci` and `npm install` run `prepare`, and `husky` writes `.husky/_/pre-push` again. The `npm ci` step of the first `lci run` (default mode, the working tree of the user) already does this: after one `git push` the lci hook is gone and nobody is told.

Hook scripts that find their work by `$0` are the general case (husky, multi-call hook dispatchers such as `run-parts "$0.d"`). Hooks that name their type in the script (git-lfs) are fine.

**Likely cause:** `internal/hook/hook.go` `Script` / `Install`: the chained copy runs under another `$0`. It could be kept in a subfolder with the same file name, but husky reads its parent folder too; for `core.hooksPath` that ends in `.husky/_`, the right place for lci is a line in `.husky/pre-push`, which survives `npm ci` (install could refuse there and say so).

**Repro**

```sh
{clone('ne-min-husky')}git init -q --bare ../r.git && git remote set-url --push origin "$PWD/../r.git"
npm ci                                   # sets core.hooksPath=.husky/_
git push origin HEAD; echo "rc=$?"       # husky pre-push: secret scan failed, rc=1
lci hook install                         # refused, hint: --chain
lci hook install --chain
git push origin HEAD; echo "rc=$?"       # 1/1 jobs passed, rc=0: the user hook did not run
head -3 .husky/_/pre-push                # the husky file again: the lci hook is gone
```

{SAME}''')

add('ne4', 'ne-min-indexlock', '`lci run` and `lci watch` take `.git/index.lock` in the repository of the user: a `git add`, `git commit` or `git rebase` at the same time fails with "Unable to create index.lock: File exists", and a rebase stops half way', f'''
Minimal workflow (fixture `ne-min-indexlock`; any workflow does it):

{wf('ne-min-indexlock')}
**Expected:** GitHub runs in its own clone ({RUN}51387009831). A tool that works in the background in the repository of the user must not break his git commands; git has `GIT_OPTIONAL_LOCKS=0` for this (git-status(1), "Background Refresh"), and editors set it.

**Actual (lci):** each run starts `git status` (clean check at the start and the end, plan, watch) without `GIT_OPTIONAL_LOCKS=0`. `git status` then holds `.git/index.lock` while it looks at the working tree and writes the refreshed index. Measured in a repository with 4000 small files:

| at the same time as lci | failed |
|---|---|
| `lci watch`; save a file, `git commit -am` 0.3 to 0.65 s later | 2 of 35 commits |
| `lci run` in a loop; `git add -A && git commit` in a loop | 10 of 161 |
| the same with `GIT_OPTIONAL_LOCKS=0` in the environment of lci | 0 of 216 |
| `lci run` in a loop; `git rebase` of 12 commits | 5 of 12 rebases stopped |

```
fatal: Unable to create '<repo>/.git/index.lock': File exists.
Another git process seems to be running in this repository, e.g. an editor opened by 'git commit'. ...
hint: Could not execute the todo command
hint:     pick 7b56f1c r10
hint: It has been rescheduled; ...
```

The commit does not happen, and the rebase stays open in the middle. "Save, then commit" is the normal use of `lci watch`: the run starts one interval (1 s by default) after the save, about when the user commits. An agent that commits while `lci run` works in the background has the same problem. The lock is held longer in a larger tree.

**Likely cause:** `internal/git/git.go` `hostRun`: `Env: []string{{"GIT_TERMINAL_PROMPT=0", "LC_ALL=C"}}` has no `GIT_OPTIONAL_LOCKS=0`.

**Repro**

```sh
{clone('ne-min-indexlock')}mkdir d && for i in $(seq 4000); do echo x > d/f$i; done && git add -A && git commit -qm files
(for i in $(seq 60); do lci run --no-cache; done) >/dev/null 2>&1 &
for i in $(seq 120); do echo $i > a.txt; touch d/*; git add -A && git commit -qm c$i || echo "FAILED $i"; done
# again with GIT_OPTIONAL_LOCKS=0 before lci run: no failure
```

{SAME}''')

add('ne5', 'ne-min-watchloop', '`lci watch` starts itself again without an end when a step writes a file with a new name in each run (`junit-<time>.xml`, `.coverage.<host>.<pid>`), or when two workflows write into the paths of each other', f'''
Minimal workflow (fixture `ne-min-watchloop`; `reports/` is not in `.gitignore`):

{wf('ne-min-watchloop')}
**Expected (GitHub):** {RUN}51385485860: one run for the push. ADR 0118 wants the same of watch: "otherwise a run that writes a counter or a timestamp would start itself again and again", and at most "one more run".

**Actual (lci):** `lci watch` never comes to rest: 40 runs in 15 s, with nobody at the keyboard, and one more file in the tree of the user for each. Each `watch.change` has `during_run: true` and one new file:

```
watch.change files=["reports/junit-1798043680785875413.xml"] during_run=true
watch.run    run=2 ok=true
watch.change files=["reports/junit-1798043681164018120.xml"] during_run=true
...
```

- The same with a file name that holds a process id (as `coverage run -p` does with `.coverage.<host>.<pid>.<random>`; tested with a one-line Python script that writes such a name): 33 runs in 15 s.
- A file with one fixed name and new content (`date > out.txt`) stops after 2 runs, as the ADR says.
- Two workflows with path filters: `a.yml` (`paths: [src/a/**, gen/b/**]`) writes `gen/a/out.txt`, `b.yml` (`paths: [src/b/**, gen/a/**]`) writes `gen/b/out.txt`, both with a time in the file. After one edit in `src/a` and one in `src/b`, watch runs `a.yml`, `b.yml`, `a.yml`, ... : 31 runs in 12 s. On GitHub a run pushes nothing, so there is no loop.

For a job that costs money, sends mail or runs for minutes, this keeps the machine busy until the user looks.

**Likely cause:** `internal/cli/cmd_watch.go` `runWatch`: `wrote` holds the paths that the last run changed, and only the same path in the next run is left out. A new name is never in it, and with narrowed runs `wrote` has only the files of the last workflow. A limit on follow-up runs in a row (no edit from outside between them), or a set that grows until a change comes while no run is active, stops all three.

**Repro**

```sh
{clone('ne-min-watchloop')}timeout 15 lci watch --json --interval 300 | grep -c '"event":"watch.run"'   # about 40
ls reports | wc -l
```

{SAME}''')

add('ne6', 'ne-min-watchmode', '`lci watch` does not see `chmod` during a run: after `chmod +x tool.sh` it stays red, after `chmod -x` it stays green (false green)', f'''
Minimal workflow (fixture `ne-min-watchmode`; `tool.sh` is committed without the executable bit):

{wf('ne-min-watchmode')}
**Expected (GitHub):** {RUN}51385497713: `./tool.sh` fails with exit code 126 (`Permission denied`). A commit with the other mode gives the other result.

**Actual (lci):** the step fails, the user sees `Permission denied` and runs `chmod +x tool.sh` while job `slow` still works. After the run watch waits; no `watch.change` comes, also not at the full scan. The last `watch.run` stays `ok: false`, while a new `lci run --no-cache` of the same tree is green (5 of 5). The other direction is a false green: `tool.sh` is 755, `chmod -x` during the run, watch stays `ok: true`, a new run fails (5 of 5). A `chmod` while no run is active is seen.

The same happens when a file is replaced during the run by a symlink to a file with the same bytes (`cp cfg shared; ln -sf shared cfg`): a job that checks for a regular file is not run again.

**Likely cause:** `internal/fswatch/contents.go` `Contents.Changed`: the stamp moved (ctime), then `hashFile` compares only the bytes, through the symlink (`os.Open`). `Stamp` and `hashed` do not have the mode or the file type.

**Repro**

```sh
{clone('ne-min-watchmode')}lci watch --json --interval 300 > ../w.ndjson & sleep 2.5
chmod +x tool.sh          # job slow still runs
sleep 8; grep -c watch.change ../w.ndjson; grep -o '"ok":[a-z]*' ../w.ndjson | tail -1    # 0 changes, ok false
kill -INT $!; lci run --no-cache    # 2/2 jobs passed
```

{SAME}''')

add('ne7', 'ne-min-watchinputs', '(low) `lci watch` does not see changes that lci itself counts as input: a new HEAD with the same files (`git commit --amend`, `git switch -c release-1`), the `secret_file`, an ignored `.lci.yml`: the last result stays green', f'''
Minimal workflow (fixture `ne-min-watchinputs`):

{wf('ne-min-watchinputs')}
**Expected (GitHub):** {RUN}51387020834 (green for this commit message and branch). The commit message and the branch name decide the result: a push with the subject `WIP: x` fails `lint-message`, a branch `release-1` runs `release-check`.

**Actual (lci):** `lci watch` runs once, green. Then:

| change | `watch.change` | next `lci run` (cache on) |
|---|---|---|
| `git commit --amend -m 'WIP: x'` | none in 40 s | `lint-message` fails |
| `git switch -c release-1` | none | `release-check` fails |
| new value in `secret_file: .env` (ignored by git, as it must be) | none | runs again with the new value |
| edit of `.lci.yml` when git ignores it | none | runs again with the new `vars` |

(5 of 5 for the first two.) The leg cache has all four in its key (commit, branch, HMAC of the secret values, `env` and `vars` of an ignored `.lci.yml`; ADR 0037), so `lci run` knows that the old result does not count any more, and watch does not. The description of the command says "waits for a change of a file that git tracks or does not ignore", so the first two are a gap in the design; but it also says "A change in .github or .lci.yml runs all", without the exception for an ignored `.lci.yml`. A commit of the tested edits is not run either, so `lci status` has `local: null` and `guard.sha_mismatch` for HEAD although watch is on.

**Likely cause:** `internal/fswatch/watcher.go` `gitDirKind`: `HEAD` and the branch ref are `pathSkip`; an `index` event makes a full scan, but the scan compares only file stamps. `internal/cli/cmd_watch.go` gives the watcher no other files (`secret_file`, `.lci.yml`).

**Repro**

```sh
{clone('ne-min-watchinputs')}lci watch --json --interval 300 > ../w.ndjson & sleep 3
git commit -q --amend -m 'WIP: x'; sleep 5
grep -c watch.change ../w.ndjson      # 0
kill -INT $!; lci run                 # lint-message fails
```

{SAME}''')

add('ne8', 'ne-min-tagrelease', '`lci init --triggers --write` on a release workflow (`on: push: tags:`): a tag no longer starts it on GitHub, and from then on each `lci run` on any branch runs the publish job on the machine of the user', f'''
Minimal workflow (fixture `ne-min-tagrelease`, next to a normal `ci.yml` with `on: push`):

{wf('ne-min-tagrelease', 'release.yml')}
**Expected (GitHub):** {RUN}51385519653: a push to a branch runs only `ci.yml`; `release.yml` waits for a tag. lci agrees before the patch: `1/1 jobs passed`, only `ci.yml/test`. ADR 0065 promises for after the patch: "a plain `lci run --json` and `lci push --json` run the same jobs as before; dispatch-only workflows stay out of the default plan."

**Actual (lci):** `lci init --triggers --write` patches `release.yml` too:

```diff
+# lci:local-triggers push - lci runs these on this machine
 on:
-  push:
-    tags: ["v*"]
+  workflow_dispatch:
```

1. The next `lci run` on `main` runs `release.yml/publish` (`2/2 jobs passed`, `DIFF::publish=main`). A real release job has `npm publish`, `gh release create`, `docker push` or `twine upload` here, and in the default mode it runs with the login of the user (`~/.npmrc`, `gh auth`, docker). `lci push` and the pre-push hook start it as well.
2. `git push origin v1.2.0` starts nothing on GitHub any more. The command prints the diff, but no note that the release of the project is now off.

A push trigger with only `tags:` (or `tags-ignore:`) never matches a branch push, so lci does not cover it, and it should stay, as `release:` and `schedule:` do.

**Likely cause:** `internal/initcmd/triggers.go` `ManualPatch` removes each key in `replaced` (`push`, `pull_request`) without a look at its filters; `Workflow.LocalTriggers` then plans it with `filter: none` (ADR 0065). ADR 0065 names `branches` and `paths` as lost on purpose, not `tags`.

**Repro**

```sh
{clone('ne-min-tagrelease')}lci run                               # 1/1: ci.yml/test
lci init --triggers --write && git commit -qam triggers
lci run                               # 2/2: release.yml/publish ran on the branch
```

{SAME}''')

add('ne9', 'ne-min-indexlock', '(main only) `lci watch --json | head -3`: watch goes on after the reader of its output is gone and runs the workflows at each save, with nobody to read it; the pipeline never ends', f'''
Fixture `ne-min-indexlock` (any workflow; GitHub: {RUN}51387009831).

**Expected:** a program whose standard output is closed ends, as `lci watch` of 5b2d0a9 does (and `tail -f`, `npm run watch`, ...).

**Actual (lci main e0abca6):** `lci watch --json | head -n 1`: `head` prints `watch.start` and exits. lci stays (5 of 5, also without `--json`), runs the workflows at each later save, and drops the events. The shell waits for the pipeline without an end. When the reader is an agent or an editor plugin that was stopped, an invisible lci keeps running the jobs in the working tree of the user until he finds the process. Only at SIGTERM it says `lci: write result: write /dev/stdout: broken pipe`.

| build | process after the reader closed | runs after 3 more saves |
|---|---|---|
| main e0abca6 | lives | 4 |
| 5b2d0a9 | ended | 1 |

**Likely cause:** main ignores SIGPIPE in the lci process, so that steps get it ignored as on GitHub (`internal/executor/proc_unix.go` `ignoreSIGPIPE`). A write to a closed standard output is then only an error, and `internal/output` `Events.Event` and the `fmt.Fprintf` calls of `internal/cli/cmd_watch.go` do not look at it. watch should stop at the first failed write.

**Repro**

```sh
{clone('ne-min-indexlock')}(lci watch --json --interval 300 & echo $! > ../pid; wait) | head -n 1 &
sleep 1; for i in 1 2 3; do echo $i > a; sleep 1.5; done
kill -0 "$(cat ../pid)" && echo "lives"; ls .git/lci/runs | wc -l      # lives, 4
kill "$(cat ../pid)"
```

{V}5b2d0a9 ends at the first write after the reader is gone, so this is "(main only)".''')
if __name__ == '__main__':
    json.dump(F, open(f'{H}/issues-ne.json', 'w'), indent=1, ensure_ascii=False)
    tail = open(f'{H}/ne_tail.md').read() if os.path.exists(f'{H}/ne_tail.md') else ''
    with open(f'{H}/ne.md', 'w') as o:
        o.write('# NE: the edit loop (lci watch, init, hook, edit histories, watchers in steps), lci main e0abca6\n\nLinux only (Ubuntu 24.04 host). Written by `findings/ne_write.py`.\n\n')
        for i, x in enumerate(F, 1): o.write(f'## {i}. {x["title"]}\n\n- Key {x["key"]}. OS: linux.\n- Duplicate check: `dd.py`, findings/issues-*.json: no match.\n\n{x["body"]}\n')
        o.write(tail)
