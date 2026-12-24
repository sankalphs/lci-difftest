#!/usr/bin/env python3
"""Write findings/issues-md.json (the minimal workflows come from fixtures/md-min-*)."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
T = '`' * 3


def wf(fx, name):
    return open(f'{R}/fixtures/{fx}/.github/workflows/{name}').read().strip()


def repro(fx, extra):
    return f'''**Repro**

{T}sh
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
{extra}
{T}'''


def issue(key, fx, title, body, label='bug'):
    return {'key': key, 'fx': fx, 'title': title, 'body': body.strip() + '\n', 'label': label}


V = '**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '
out = []

out.append(issue('md1', 'md-min-needsall',
 'Jobs in stages (each job needs all jobs of the stage before) take exponential time: 55 `echo` jobs in 11 stages of 5 take 152 s and 700 MB in lci, and each more stage about 6 times as long', f'''
Minimal workflow (fixture `md-min-needsall`): 55 jobs in 11 stages of 5. Each job runs one `echo` and has `needs:` with all 5 jobs of the stage before it:

{T}yaml
jobs:
  s0_0: {{runs-on: ubuntu-latest, steps: [{{run: echo}}]}}
  # ... s0_1 to s0_4
  s1_0: {{needs: [s0_0, s0_1, s0_2, s0_3, s0_4], runs-on: ubuntu-latest, steps: [{{run: echo}}]}}
  # ... to s10_4
{T}

**Expected (GitHub):** {RUN}51462492259: all 55 jobs are green.

**Actual (lci):** the run is green, but takes 152 s and 707 MB. The steps need almost no time. Smaller files of the same form:

| stages of 5 jobs | 5 | 6 | 7 | 8 | 9 | 11 |
|---|---|---|---|---|---|---|
| lci main | 1.1 s | 0.9 s | 1.0 s | 1.6 s | 4.2 s | 152 s |
| 5b2d0a9 | 0.1 s | 0.2 s | 0.2 s | 0.8 s | 3.1 s | more than 55 s |

One more stage takes 5 to 6 times as long: 13 stages would take more than an hour (calculated, not run). A chain in which each job needs all earlier jobs doubles with each job: 16, 19 and 22 jobs take 1.0, 1.4 and 5.2 s; a run with 40 jobs was stopped at its time limit of less than 2 minutes, not done.

**Likely cause** (from the source): `getNeedsTransitive` in `internal/act/exprparser/functions.go`. It walks each path from the job up to the first stage and keeps no set of the jobs that it has seen, so it visits 5^n jobs and returns a list with that many names. `success()` and `failure()` call it, also the implied `success()` of a job without `if:`. A set of seen job ids fixes it.

{repro('md-min-needsall', 'time lci run --json --no-cache      # 152 s on 4 cores')}

{V}5b2d0a9 has the same growth, so this is not "(main only)".'''))

out.append(issue('md2', 'md-min-boxcred',
 '(main only) --isolate: in a `container:` job, git does not get the credentials of actions/checkout@v6: `git push` and `git fetch` of a private repository have no token (false red)', f'''
Minimal workflow (fixture `md-min-boxcred`):

{T}yaml
{wf('md-min-boxcred', 'boxcred.yml')}
{T}

**Expected (GitHub):** {RUN}51463496624: both legs are green. git in the container finds the token of the checkout, `header=AUTHORIZATION: basic`, for v5 and for v6.

**Actual (lci, `--isolate`, with a `GITHUB_TOKEN` secret):** the `v5` leg is green. In the `v6` leg `git config --get http.https://github.com/.extraheader` gives nothing, and the step fails. So git sends no credentials, and a `git push`, `git fetch` or `git ls-remote` that needs them fails in the container. Only the header was tested, not a real push. Host jobs with v6 are right, also from a path with a space, through a link and in a worktree.

**Likely cause:** `persistCredentials` in `internal/shims/fresh.go`. For v6 it writes `includeIf.gitdir:` entries for the host path of the workspace and for `/github/workspace/.git` (the path in a docker action). A job container has the repository at `/__w/<repo>/<repo>` and the temp folder at `/__w/_temp`, so no entry matches there. It needs an entry `includeIf.gitdir:/__w/<repo>/<repo>/.git.path` = `/__w/_temp/git-credentials-<uuid>.config`.

{repro('md-min-boxcred', 'lci run --json --no-cache --isolate --secret-file ci/dummy.env     # a dummy token; leg box (v6) fails')}

{V}5b2d0a9 gives the header in both legs. Commit 450c6b25 (#801) brought it: a build of its parent is right, a build of the commit is wrong.'''))

out.append(issue('md3', 'md-min-newbranch',
 '(main only) (low) New branch in a clone without `origin/HEAD`: each `lci plan` and `lci run` asks the remote, also when git has no remote-tracking ref at all, and waits 15 s when the remote does not answer', f'''
Minimal workflow (fixture `md-min-newbranch`): any workflow with `on: push`.

**Expected:** ADR 0190 says "A new branch from the default branch (the usual case) makes no network call". Without a remote-tracking ref nothing can be stale, so the question to the server cannot change the plan. (The workflow itself is green on GitHub: {RUN}51465381971.)

**Actual (lci):** in a repository made with `git init` and `git remote add` (no `refs/remotes/origin/HEAD`), a branch that the remote does not have makes each `lci plan` and `lci run` call `git ls-remote --heads -- origin`. With a remote that accepts the connection and does not answer (VPN down, captive portal, slow server) each command takes 15 s more; with a normal remote it takes one round trip more.

| `lci plan`, remote does not answer | time |
|---|---|
| 5b2d0a9, and bfa6d48d~1 | 0.03 s |
| bfa6d48d, and main e0abca6 | 15.0 s |
| main, `origin/HEAD` set to `origin/main` | 0.08 s |

**Likely cause:** `GoneBranches` in `internal/git/git.go`. The two local counts that save the call run only when `in.DefaultBranch != ""`, and `DefaultBranch` reads only `refs/remotes/<remote>/HEAD`. The list of remote-tracking refs is read before `ls-remote`, but an empty list does not end the function. It can return when `refs` has no branch, and when `HEAD --not --remotes=<remote>` is the same as `HEAD` alone.

**Repro** (`findings/md_silent.py` of lci-difftest gives a git URL that never answers)

{T}sh
git clone -q https://github.com/sankalphs/lci-difftest.git d
cp -r d/fixtures/md-min-newbranch r && cd r && git init -q -b topic . && git add -A && git commit -qm x
python3 ../d/findings/md_silent.py remote 40 sh -c 'git remote add origin {{URL}}; exec lci plan --json'     # exit=0 time=15.2s
{T}

{V}Commit bfa6d48d (#784) brought it. Related: #1145 (`default_branch` is empty in such a clone).'''))

out.append(issue('md4', 'md-min-pyoffline',
 '(main only) (low) setup-python with a Python that is already in the tool cache waits for python.org when the network does not answer (stdlib test packages)', f'''
Minimal workflow (fixture `md-min-pyoffline`):

{T}yaml
{wf('md-min-pyoffline', 'ci.yml')}
{T}

**Expected (GitHub):** {RUN}51467149314: green, `DIFF::(3, 14)`. For lci: a Python that is in the tool cache needs no download, so the step should not depend on the network. ADR 0192 calls the test packages optional ("used without them, with a warning").

**Actual (lci):** Python 3.14 is in the tool cache, but has no `test` package yet: an older lci cached it, or python.org could not be reached at that time. When the network accepts connections and never answers, 5b2d0a9 runs the workflow in 0.4 s. In main the setup-python step waits 60 s for `www.python.org` (the limit of Go for an answer of a proxy) and then goes on without the packages. The next run waits again. When python.org refuses at once there is only the warning.

**Likely cause:** `EnsurePythonTests` / `AddPythonTests` in `internal/toolcache/pythontests.go` ask for `Python-<v>.tgz.sigstore` through `Store.get` (`internal/toolcache/release.go`), whose own time limit is 30 minutes (a server that stalls after the connection was not tested). This fits a large download and not an optional check. A short limit for the first answer, and a note in the tool cache after a failure so that not every step tries again, would avoid it.

{repro('md-min-pyoffline', '''# 5b2d0a9 (or any lci before cad8db57) puts 3.14 in the tool cache; no python3.14 on PATH, uv installed
<lci-5b2d0a9> run --json --no-cache
# findings/md_silent.py of the main branch: HTTPS_PROXY is a local server that never answers
python3 <lci-difftest>/findings/md_silent.py proxy 40 <lci-5b2d0a9> run --json --no-cache     # exit=0 time=0.4s
python3 <lci-difftest>/findings/md_silent.py proxy 90 lci run --json --no-cache               # exit=0 time=60.9s''')}

In a clone made with `git clone`, `origin/HEAD` is set, so md3 (the plan asks the remote) does not add to the time.

{V}5b2d0a9 does not have it. Commit cad8db57 (#756) brought it (found by reading; not bisected).'''))

out.append(issue('md5', 'md-min-boxrunnum',
 '(low) Leg cache: `github.run_number` or `github.run_attempt` in the `container:` or `services:` of a job is not in the key: the next run reuses the leg of the old number', f'''
Minimal workflow (fixture `md-min-boxrunnum`):

{T}yaml
{wf('md-min-boxrunnum', 'ci.yml')}
{T}

**Expected (GitHub):** {RUN}51465388204: both jobs print the number of the run, `box=1.0.709` and `plain=1.0.709`. A next run prints the next number in both.

**Actual (lci, with the leg cache):** the first run prints `1.0.1` twice. In the second run `plain` runs and prints `1.0.2`, but `box` is `success:cached` and keeps the result of `1.0.1`. The same happens with the `env:` of a service.

**Likely cause:** `jobReads` in `internal/runner/cache.go` lists the texts that it scans for the run number and the attempt (steps, `env:`, `if:`, `outputs:`, `defaults.run`, `runs-on`, `environment`). The `container:` and `services:` of the job are not in the list. ADR 0108 and ADR 0169 do not name this as a limit. It is the same kind of gap as #734 (closed).

{repro('md-min-boxrunnum', '''lci run --json          # box 1.0.1, plain 1.0.1
lci run --json          # box: success:cached, plain 1.0.2''')}

{V}5b2d0a9 behaves the same, so this is not "(main only)".'''))

json.dump(out, open(f'{R}/findings/issues-md.json', 'w'), indent=1, ensure_ascii=False)
md = '''# MD: regressions by reading the diff 5b2d0a9..e0abca6

Linux only (Ubuntu 24.04 host, docker 29). lci main e0abca6 against 5b2d0a9 and GitHub. Tools: `findings/md_write.py` (writes `issues-md.json`
and this file, with `md_tail.md`), `findings/md_silent.py` (a network that never answers).

'''
for o in out:
    md += f"## {o['key']}: {o['title']}\n\n{o['body']}\n"
open(f'{R}/findings/md.md', 'w').write(md + open(f'{R}/findings/md_tail.md').read())
print(len(out))
