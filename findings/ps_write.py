"""Write findings/ps.md, issues-ps.json and ps_c<N>.md from the texts below and the reports in out/ps-*."""
import json, os, re
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(H)
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
def rd(p): return open(f'{R}/fixtures/{p}').read().rstrip()
def repro(fx): return f'''**Repro**

```sh
# in a checkout of sankalphs/lci-difftest
python3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares
# or by hand
git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}
lci run --json --os-policy strict --no-cache
```

**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). '''
I = []
def add(key, fx, title, body, tail, dup):
    I.append(dict(key=key, fx=fx, title=title, body=body.strip() + '\n\n' + repro(fx) + tail, label='bug', dup=dup))

add('ps1', 'ps-min-queuemax', '`concurrency` with `queue: max`: lci still cancels the waiting jobs, so deploy legs and the jobs after them never run; and a `queue:` expression that reads a context makes lci refuse the file', f'''
GitHub added `queue: max` to `concurrency`: waiting jobs of the group stay in the queue and run one after the other. lci accepts the key (#295) and then keeps the old rule, one waiting job per group.

Minimal workflow (fixture `ps-min-queuemax`, `deploy.yml`):

```yaml
{rd('ps-min-queuemax/.github/workflows/deploy.yml')}
```

**Expected (GitHub):** {U}51264953613: all four `deploy` legs run in turn and succeed, `announce` runs, the run is green. The same file without `queue: max` (`single.yml`) ends `cancelled` with two of four legs run ({U}51264953456), as in lci. Separate jobs (one with `queue: ${{{{ 'max' }}}}`) and another matrix give the same result (fixture `ps-queue`, `mix.yml`, {U}51264523711).

**Actual (lci):** two of the four legs end `cancelled` with reason `cancelled:concurrency`, `announce` is `skipped:needs-failed`, `lci run` exits 1 (false red; the same in 3 of 3 runs). `gaps` is empty, so nothing says that `queue: max` was not applied.

**Second problem, same key:** `dyn.yml` has

```yaml
    concurrency:
      group: ps-deployd-${{{{ github.run_id }}}}
      queue: ${{{{ github.ref == 'refs/heads/main' && 'single' || 'max' }}}}
```

GitHub runs it ({U}51264953514, success). lci refuses the file: `Unknown Property queue (column 7)` (`config.workflow_invalid`), so no job of the file runs.

**Likely cause:** `internal/runner/concurrency.go`: a group has one `running` and one `pending` leg, and a new leg replaces `pending`. `QueueMax` (`internal/workflow/types.go`) is read only in `cancelValue`, for the check of #724. `internal/workflow/load.go:dropQueue` takes out only a literal `single` or `max`; any other value reaches act's schema, which does not know the key. The workflow level (`internal/runner/wfconc.go`) uses `QueueMax` in the same way; read in the source, not measured.

ADR 0087 says "lci keeps its default queue of a group (one pending run); `max` is not modelled". So the first problem is a known limit in the ADR, but the run does not report it, and the result is a red run with jobs that never ran.
''', '5b2d0a9 refuses the file (`Unknown Property queue`), so this is not "(main only)".',
'none for the queue itself. #295 (closed) made lci accept the key and says "How lci\'s local groups should treat `queue: max` was not tested here"; #724 (closed) is the combination with `cancel-in-progress`.')

d = 'ps-min-stripped/.github/workflows/'
add('ps2', 'ps-min-stripped', 'Expressions in service `command`/`entrypoint`, `environment.deployment` and `snapshot.if` are not checked, and `snapshot.version: \'1.2\'` passes: lci runs green, GitHub refuses the file', f'''
lci takes these newer keys out of the file before act's schema check, so their expressions are checked by nobody. A name that is not allowed there, a typo or a syntax error passes.

Minimal workflow (fixture `ps-min-stripped`, `svc-command.yml`; `secrets` is not available in a service `command`):

```yaml
{rd(d + 'svc-command.yml')}
```

One file per other case:

```yaml
    environment: {{name: ps-env, deployment: "${{{{ secrets.DEPLOY != '' }}}}"}}                             # dep-secret.yml
    environment: {{name: ps-env, deployment: "${{{{ github.event_nam != 'push' && notactx.x }}}}"}}          # dep-typo.yml
    snapshot: {{image-name: img, if: "secrets.X != ''"}}                                                # snap-if.yml
    snapshot: {{image-name: img, version: '1.2'}}                                                       # snap-version.yml
```

**Expected (GitHub):** each file is an invalid workflow file: the run fails with no jobs.

| File | GitHub run |
|---|---|
| `svc-command.yml` | {U}51264959320 |
| `dep-secret.yml` | {U}51264963115 |
| `dep-typo.yml` | {U}51264965162 |
| `snap-if.yml` | {U}51264961083 |
| `snap-version.yml` | {U}51264967027 |

`dep-good.yml` (`deployment: ${{{{ github.ref_name == 'main' }}}}`) runs on both sides. In `svc-command.yml` the job `unit` is not related to the service, but GitHub does not run it either.

**Actual (lci):** `lci run` exits 0, `invalid_workflows` is empty and the jobs pass (false green). In `svc-command.yml` the job `db` is skipped by its `if:` and `unit` passes.

More refused values that lci runs green (fixtures `ps-load`, `ps-load2`):

- service `command`/`entrypoint`: unknown name ({U}51264622733), `runner.*` ({U}51264636467), syntax error ({U}51264632970);
- `deployment`: `env.*` ({U}51264608908), a function that is not allowed ({U}51264605332), syntax error ({U}51264619547);
- `snapshot.if`: unknown name ({U}51264209259), syntax error ({U}51264616187); an expression with an unknown name as `snapshot` ({U}51264638378);
- `snapshot.version`: `1` ({U}51264242546), an unquoted number ({U}51264614544), `1.x` ({U}51264612888). GitHub takes only `<number>.*`.

**Likely cause:** `internal/workflow/load.go`: `serviceOverrides` and `environmentDeployments` cut the value out of the text that act checks; `environmentDeployments` only looks for `${{{{`. `validSnapshot` accepts any scalar as `if` and as `image-name`. `snapshotVersionRE` is `^[0-9]+(\\.|$)`; the runner's own rule is two parts, a number and `*`. The cut values need the expression check of their schema type (allowed contexts and functions).

A `deployment` expression that is valid but gives no boolean (`${{{{ github.ref_name }}}}`) is already reported in a comment on #129 and is not counted here.
''', '5b2d0a9 behaves the same, so this is not "(main only)".',
'#129 (closed) covers a literal `deployment` value, a missing `name` and `snapshot.version: abc`; a comment there covers a valid `deployment` expression that gives no boolean. Names that are not allowed, syntax errors, service `command`/`entrypoint`, `snapshot.if` and `1`/`1.2` as version are not reported.')

a = rd('ps-min-artctx/.github/workflows/w.yml')
ctx = a[a.index('  context:'):a.index('  envnames:')].rstrip(); bg = a[a.index('  background:'):]
add('ps3', 'ps-min-artctx', '`github.artifacts` and `github.artifacts_list` are empty in lci; a background step\'s `GITHUB_ARTIFACTS` entry is missing until the `wait`; an entry `app/` for a file passes', f'''
Three differences in the artifact declaration files (ADR 0119). Fixture `ps-min-artctx` (`app` is a small committed file):

```yaml
on: push
jobs:
{ctx}
{bg}
```

**Expected (GitHub):** {U}51264965251

- `context`: success. The two context properties hold the paths, equal to `$GITHUB_ARTIFACTS` and `$GITHUB_ARTIFACTS_LIST`; the list has the subject `app`.
- `background`: success. The list of a later foreground step has `app` when the background step has ended, before the `wait`.
- `slash`: failure. `app/` is not a file.

**Actual (lci):**

- `context`: failure. `${{{{ github.artifacts }}}}` is empty, so the step is `echo app >> ""` and fails (false red). A script that only reads the list gets an empty path.
- `background`: failure. The list is `{{"version":1,"subjects":[]}}` before the `wait` (false red; the same in 3 of 3 runs).
- `slash`: success (false green).

In the realistic workflow `ps-real2` ({U}51265423900) the job `parallel` is green on GitHub and red in lci because of `${{{{ github.artifacts }}}}`.

**Likely cause:**

1. The github context gets `env`, `path`, `output`, `state` and `step_summary` for each step but not these two. ADR 0119 lists this under "Not done".
2. ADR 0196 merges the artifacts of a background step at the `wait`, together with its outputs and environment. On GitHub outputs and environment wait, declared artifacts do not.
3. `internal/runner/artifacts.go:fileSubject` joins the path with `filepath.Join`, which drops the trailing slash.

All other forms that were tried match (31 forms in fixture `ps-art`, {U}51264513479: `file://`, `oci://`, CRLF, CR, BOM, blanks, links, conflicts, missing files, quotes, `=`, other schemes).
''', '5b2d0a9 has no `GITHUB_ARTIFACTS` support and refuses `wait`, so this is not "(main only)".',
'none for these. #688 (closed) added the files; #593 and #94 (closed) are the same kind of gap for `github.env`, `github.path` and `github.output`.')

add('ps4', 'ps-min-compout', '(low) Composite `outputs.*.value` sees another github context: `github.action_status` is `success` (GitHub: empty) and `github.action` is empty (GitHub: the id of the calling step)', f'''
Follow-up to #536, which fixed `github.action_path` in the same place. GitHub evaluates the outputs in the context of the calling step.

Fixture `ps-min-compout`, `ok/action.yml`:

```yaml
{rd('ps-min-compout/ok/action.yml')}
```

Workflow (`bad` is the same action with `run: exit 1`):

```yaml
{rd('ps-min-compout/.github/workflows/w.yml')}
```

**Expected (GitHub):** {U}51264971204: `good=[] [good] [] [good-j]`, `bad=[] [bad] []`, and the last step is skipped.

**Actual (lci):** `good=[success] [] [] [-j]`, `bad=[success] [] []`, and the last step runs. The failed action also reports `status` = `success`, so a step or job that is gated on such an output runs in lci and is skipped on GitHub. An output that uses `github.action` as an id or file name is empty in lci.

The realistic workflow `ps-real2` ({U}51265423900) shows it too: the step with `if: steps.s.outputs.id == 's'` runs on GitHub and is skipped in lci.

**Likely cause:** `internal/runner/action.go` (`composite`): `cc.Github.Extra["action_status"]` is set for each inner step and is still set when the outputs are evaluated, and `github.action` of the calling step is not put back; only `ActionPath` is (#536).
''', '5b2d0a9 gives the same values for `status` and `action`, so this is not "(main only)".',
'#536 (closed) is `github.action_path` only; #414 (closed) is `github.action` in job outputs; #533 (closed) introduced `action_status` for the timeout case.')

add('ps5', 'ps-min-slim15', '`runs-on: ubuntu-slim`: GitHub cancels the job after 15 minutes, also with `timeout-minutes: 30`; lci has no such limit and passes', f'''
Minimal workflow (fixture `ps-min-slim15`):

```yaml
{rd('ps-min-slim15/.github/workflows/w.yml')}
```

**Expected (GitHub):** {U}51265419540: the job starts at 06:24:19 and is stopped at 06:39:33. Annotation: `The job has exceeded the maximum execution time of 15m0s`. The step `sleep 1000` is cancelled, the next step is skipped, the `always()` step prints `cancelled`, and the job and the run end `cancelled`. The larger `timeout-minutes` does not help. The docs give the same limit for single-CPU runners.

**Actual (lci):** the job runs for about 17 minutes and passes, exit 0 (false green). `gaps` is empty and the plan has no note for the job.

**Likely cause:** `internal/planner/os.go` knows `ubuntu-slim` only as a hosted Linux label. The job timeout in `internal/runner` comes from `timeout-minutes` or the default, not from the label. The limit could be the smaller of the job timeout and 15 minutes for this label, or at least a note when `timeout-minutes` is over 15. A local machine has another speed than the one-CPU runner, so a job near the limit can differ in both directions.
''', 'Not run with 5b2d0a9, so "(main only)" is not claimed.', 'none (`ubuntu-slim`, `15 minutes`, `maximum execution time`).')

C = {
157: f'''Checked on main e0abca6 (differential testing, Linux): `timezone: Local` in `on.schedule` is refused by lci and accepted by GitHub.

```yaml
{rd('ps-load/.github/workflows/tz-local.yml')}
```

GitHub: the push run of the file succeeds ({U}51264272927). lci: `on.schedule: invalid timezone 'Local': it must be an IANA time zone name, such as UTC or America/New_York`, and no job of the file runs. Low: nobody should write it, but the whole file is lost. When GitHub starts such a schedule was not measured. `EST5EDT`, `Zulu`, `Factory` and `America/Coyhaique` are accepted on both sides. Fixture `ps-load`, file `tz-local.yml`.
''',
724: f'''Checked on main e0abca6 (differential testing, Linux): the literal `cancel-in-progress: true` beside `queue: max` is now refused at load, as on GitHub. The same value as an expression is not:

```yaml
    concurrency:
      group: q3
      queue: max
      cancel-in-progress: ${{{{ true }}}}
```

GitHub refuses the file, no job runs ({U}51264273118; at workflow level with `${{{{ github.ref != 'x' }}}}` {U}51264642127). lci loads the file, fails this job at run time with the right message, and runs the other jobs of the file. Both sides are red, so this is low. Fixtures `ps-load` (`queue-cipexpr.yml`) and `ps-load2` (`qw-cip.yml`). At workflow level `lci run` reports the job as failed but its leg as `skipped`, reason `skip:if-false`.
''',
58: f'''Checked on main e0abca6 (differential testing, Linux): two runner variables that GitHub sets in every step are still unset in lci: `GITHUB_RETENTION_DAYS` (`90`) and `ACTIONS_ORCHESTRATION_ID` (`<run guid>.<job id>.__default`). A step with `set -u` that reads one of them passes on GitHub and fails in lci with `unbound variable`. Fixture `ps-min-artctx`, job `envnames` ({U}51264965251).
'''}
def main():
    json.dump([{k: v for k, v in i.items() if k != 'dup'} for i in I], open(f'{H}/issues-ps.json', 'w'), indent=1, ensure_ascii=False)
    for n, t in C.items(): open(f'{H}/ps_c{n}.md', 'w').write(t)
    o = ['# PS: GitHub Actions features and changes of 2025 and 2026, lci main e0abca6', '',
         'Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. Tools: `findings/ps_tool.py` (push, run, fetch, compare per workflow file), `findings/ps_gen1.py`, `ps_gen2.py`, `ps_gen_art.py` (fixtures), `findings/ps_write.py` (writes this file, `issues-ps.json`, `ps_c<N>.md`).', '']
    for n, i in enumerate(I, 1):
        o += [f'## {n}. {i["title"]}', '', f'- Key {i["key"]}. OS: linux.', f'- Duplicate check: {i["dup"]}', '', i['body'], '']
    o += ['## Comment candidates', ''] + [f'- #{n}: `findings/ps_c{n}.md`' for n in C] + ['', open(f'{H}/ps_notes.txt').read().rstrip(), '', '## Fixture runs', '',
          '`REFUSED` = the run has no jobs. `lci` is the result of the file in `lci run`.', '', '| Fixture | File | Result | GitHub run |', '|---|---|---|---|']
    for fx in ['ps-load', 'ps-load2', 'ps-ctx', 'ps-art', 'ps-queue', 'ps-min-queuemax', 'ps-min-stripped', 'ps-min-artctx', 'ps-min-compout', 'ps-min-slim15', 'ps-nest', 'ps-real1', 'ps-real2']:
        try: g = json.load(open(f'{R}/out/{fx}/ps-gh.json'))['runs']; rep = open(f'{R}/out/{fx}/ps-report.md').read()
        except OSError: continue
        for f, v in sorted(g.items()):
            m = re.search(r'^(same|DIFF) ' + re.escape(f) + r' ', rep, re.M)
            o.append(f"| `{fx}` | `{f}` | {'match' if m and m[1] == 'same' else 'differs'}; GitHub {v['c']}{'' if v['n'] else ' (REFUSED)' if v['c'] != 'skipped' else ''} | {v['url']} |")
    open(f'{H}/ps.md', 'w').write('\n'.join(o) + '\n')
main()
