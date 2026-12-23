"""Writes findings/pq.md, findings/issues-pq.json and findings/pq_c<N>.md."""
import json, os
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
BG = 'lci 5b2d0a9 refuses background steps, so this is not a regression.'
def rd(p): return open(os.path.join(R, 'fixtures', p)).read().rstrip()
def wf(fx): return rd(f'{fx}/.github/workflows/w.yml')
F = []
def add(fx, title, yaml, exp, act, cause, dup):
    k = f'pq{len(F) + 1}'
    b = (f'Background steps (#701, ADR 0196). Minimal workflow (fixture `{fx}`):\n\n```yaml\n{yaml.strip()}\n```\n\n**Expected (GitHub):** {exp}\n\n**Actual (lci):** {act}\n\n'
         f'**Likely cause:** {cause}\n\n**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {fx}   # pushes fx/{fx}, runs lci, compares\n# or by hand\n'
         f'git clone -q -b fx/{fx} https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\nlci run --json --os-policy strict --no-cache\n```\n\n'
         f'**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). {BG}\n')
    F.append((dict(key=k, fx=fx, title=title, body=b, label='bug'), dup))

add('pq-min-coe',
 "`continue-on-error:` of a background step that reads the step's own outputs or GITHUB_ENV writes: GitHub does not see them and fails the job; lci tolerates the failure (false green)",
 wf('pq-min-coe'),
 f"""{RUN}51260996761: `output`, `env` and `parallel` are `failure`: the step is `failure/failure`, the wait fails and `next` does not run. `foreground` (control) is `success`.""",
 "all four jobs are `success`, the step is `failure/success` and `next=ran`. Three of three runs.",
 "`internal/runner/step.go:step` evaluates `continue-on-error` with the outputs and env writes of the step itself (#628), also for a step that runs in the background. On GitHub the outputs and env of a background step are deferred until a wait, and `continue-on-error` is evaluated before that, when the step ends. The rule of #628 is right for foreground steps only.",
 'none found. #628 (closed) is the foreground rule, pn2 is about `inputs` of a composite action.')

add('pq-min-cancelcomp',
 "`cancel:` of a background composite action: GitHub does not stop its inner step (a server stays up, the later inner steps can still run and the action can end `success`); lci stops it at once",
 wf('pq-min-cancelcomp') + '\n# serve/action.yml: composite; `exec python3 -m http.server`, then an `if: always()` step that writes "$RUNNER_TEMP/cleanup"\n# work/action.yml: composite; `echo x > "$RUNNER_TEMP/started"; sleep 4`, then a step that writes "$RUNNER_TEMP/second"',
 f"""{RUN}51261009764

| job | GitHub (3 of 3 legs) | lci |
|---|---|---|
| `server` | `outcome=cancelled server=up` | `outcome=cancelled server=down` |
| `short` | `w=success second=ran` | `w=cancelled second=not-run` |
| `run_step` (control, 1 leg) | `outcome=cancelled server=down` | equal |""",
 "see the table; three of three runs. The jobs are green on both sides, but a step that starts a new server on the same port, or that reads what the action writes, gets another result.",
 "`internal/runner/background.go:control` stops the context of the whole composite step, so the running inner step gets SIGINT. On GitHub the cancel reaches only the token of the composite step; each inner step has its own token, which is linked to the job only. The cancel step waits 7.5 s for the action. If the action ends in that time, it keeps its own result (`short`); if not, it is marked `cancelled` while its inner step goes on.\n\nWith a longer first inner step (`pq-sem2`, job `c_cancelcomp`, 2 of 2 legs) the inner step still runs after the cancel step on GitHub, and later the next inner step and the `if: always()` inner step run too. In lci none of them runs, not even the `if: always()` one.",
 'none found. #871 is about a `run:` step whose child ignores the signal, #866 about the env and outputs of a background composite action.')

q = wf('pq-min-queued2').split('\n')
q = '\n'.join(l for l in q if not any(f'id: s{i},' in l for i in range(2, 11))).replace("exec sleep 20'}", "exec sleep 20'}     # ... and the same for s2 to s10").replace("exec sleep 90'}", "exec sleep 90'}     # ... and the same for s2 to s10")
add('pq-min-queued2',
 "`cancel:` of a background step that still waits for one of the 10 slots: on GitHub the cancel step is `cancelled`, the step has no outcome and is `success` after `wait-all:`; lci gives `cancelled`",
 q,
 f"""{RUN}51262671283, 3 of 3 legs of `cancel_step`: `after_cancel=[]`, `after_wait_all=[success]`, `if_success=ran`; `extra` never starts (conclusion null in the API) and the step `stop extra` is `cancelled`. The job is `success`. `job_timeout`: `extra_outcome=[]`.""",
 "`after_cancel=[cancelled]`, `after_wait_all=[cancelled]`, `if_cancelled=ran`, and `stop extra` is `success`. Three of three runs. `job_timeout`: `extra_outcome=[skipped]`.",
 """`internal/runner/background.go:startBackground` (`case <-ctx.Done()`) gives the step the result `cancelled`. On GitHub the wait for a slot is outside the code that sets the result, so the step ends without one: the cancel step itself ends as cancelled, and the next wait takes the missing result as success.

The GitHub behavior looks like a defect of the runner, but a later `if: steps.extra.outcome == 'success'` runs there for a step that never started. The same in `pq-sem4` (https://github.com/sankalphs/lci-difftest/actions/runs/51261729993, job `g_queued`, 3 of 3 legs; in `h_queuedtmo` the queued steps are `success` after a second wait, `skipped` in lci).""",
 'none found. #870 is about the order in which the slots are given, #959 about a step that must be skipped.')

add('pq-min-envcase',
 "A background step that writes `http_proxy` and `HTTP_PROXY` to GITHUB_ENV: GitHub keeps one variable (first name, last value); lci keeps both",
 wf('pq-min-envcase'),
 f"""{RUN}51261003269: `background` gives `lower=[http://upper.invalid] upper=[]`. `two_steps` gives `two=[a] [b]` and `foreground` gives both values, as in lci.""",
 "`background` gives `lower=[http://lower.invalid] upper=[http://upper.invalid]`. Three of three runs.",
 "`internal/runner/background.go:mergeBackground` replays `cp.envWrites` with names in their exact case. GitHub stores the deferred env of a background step in a dictionary that ignores case, also on Linux, so two names that differ only in case are one entry until the wait. It is per step: names of two background steps do not meet.",
 'none found.')

add('pq-min-pathmove',
 "GITHUB_PATH of a background step: a directory that is already in the list moves every later directory in lci at the wait; GitHub moves only that directory (another tool runs)",
 wf('pq-min-pathmove'),
 f"""{RUN}51261738953: `after=three`, `order=one three two`.""",
 "`after=two`, `order=one two three`. Three of three runs. Before the wait both give `three`.",
 "`internal/runner/background.go:mergeBackground` keeps the common start of the two path lists and adds all following entries of the copy again. When the background step moves `one` to the end of the list, `two` follows the common start as well and is added again, before the directory of the foreground step gets its place. GitHub adds only the paths that the background step wrote. A list of the paths written by the step, as `envWrites` for env, would be enough.",
 '#865 is about the order of several background steps and a second wait; its fix does not cover this. #431 and #124 (closed) are foreground duplicates.')

add('pq-min-ffannot',
 "(low) Fail-fast cancel with background steps: lci writes `The strategy configuration was canceled ...` once per background step, and `The operation was canceled.` for each cancelled background step; GitHub writes the first once and the second never",
 wf('pq-min-ffannot'),
 f"""{RUN}51261014245: leg `t (servers)` has one annotation: `The strategy configuration was canceled because "t.fails" failed`. The control `foreground (sleeps)` has this one and `The operation was canceled.`""",
 "`t (servers)` has six annotations: each text three times, once per background step. `foreground` is equal to GitHub. Three of three runs. With five background steps it is five times (`pq-cancel`, job `ff_full`).",
 """`internal/runner/leg.go:failFastCanceled` tests `lr.failFastNoted`, but each background step has its own copy of it (`background.go:forBackground`), and the merge comes too late. `internal/runner/output.go:canceled` writes the second text also for background `run:` and node steps; GitHub does this only for foreground steps and for the inner step of a composite action. The second text is also too much after a job timeout and after a cancel by a concurrency group (`pq-cancel`, https://github.com/sankalphs/lci-difftest/actions/runs/51259304243).""",
 '#99 and #694 (closed) are about the foreground annotation.')

add('pq-min-surrogate',
 "(low) A background step whose annotation message is cut inside a surrogate pair does not fail the job in lci; GitHub fails it, as for a foreground step (false green)",
 wf('pq-min-surrogate'),
 f"""{RUN}51261744479: both jobs are `failure`.""",
 "`background` is `success`, `foreground` is `failure`. Three of three runs.",
 "`internal/runner/annotation.go:annotated` sets `loneSurrogate` in the result of the leg copy that the background step has; `internal/runner/background.go:mergeBackground` merges `annKept`, `annOmitted` and `noCache` of the copy, but not `loneSurrogate`.",
 '#712 (closed) is the foreground case. ph has other open points of the same rule (outputs, 50th annotation), not this one.')

add('pq-min-anncap',
 "(low) The limit of 50 annotations per job does not hold for background steps that run at the same time: lci keeps up to 10 for each of them",
 wf('pq-min-anncap'),
 f"""{RUN}51262430036: 50 annotations in `background` and 50 in `foreground` (check run annotations API).""",
 "`background` has 70 annotations in `result.json`, `foreground` has 50. The same in `pq-sem5` (73 lines written by 8 steps: 72 in lci, 50 on GitHub).",
 "`internal/runner/annotation.go` counts with `lr.res.annKept`; each background step starts with a copy of the counter (`background.go:forBackground`), and the counters are added only at the wait.",
 '#203 (closed) added the limit.')

C = {
'868': f"""The same holds for the two other ways to cancel a job (fixture `pq-cancel`, {RUN}51259304243, lci main e0abca6, Linux): a fail-fast cancel by a matrix sibling (`ff_full`), and a cancel by an in-workflow `concurrency` group with `cancel-in-progress: true` (`conc_a`). `tmo_full` is the same job with `timeout-minutes: 1`.

| step after the cancel | GitHub (all three jobs) | lci (all three jobs) |
|---|---|---|
| `{{if: always(), background: true, run: ...}}` | never runs, conclusion null | runs, `success` |
| `wait:` of two steps that the cancel stopped | `cancelled` | `success` |
| `wait-all:` with cancelled steps and one failed step | `cancelled` | `failure` |

The lci results are equal in three runs. The rest of these jobs is equal on both sides: outcome, conclusion, outputs and env of the background steps, `trap ... INT` output, `if: cancelled()` / `always()` / `failure()` foreground steps, and the job outputs seen by the next job. A cancel by a user was not tested.
""",
'872': f"""Two more texts around `timeout-minutes` (fixture `pq-sem6`, {RUN}51263135040, lci main e0abca6, Linux). Display only: results and steps are equal.

- A `timeout-minutes:` expression that fails (`${{{{ fromJSON('x') }}}}`) on a background step: GitHub writes no annotation, lci writes `The template is not valid. ...` and `An error occurred when attempting to determine the step timeout.` On a foreground step both sides write the two.
- A step with `timeout-minutes: 1` that uses a composite action: GitHub writes `The action has timed out.`, lci `The action 'Run exec sleep 100' has timed out after 1 minutes.` with the name of the inner step. This one is the same in the foreground and in the background.
"""}

T = [
 ('pq-cancel', 'cancel by fail-fast, job timeout and concurrency with server, trap, node, composite, failed and done background steps; job outputs', 'comment on #868, pq6'),
 ('pq-sem2', 'matchers, env case, more than 10 steps, posts, cancel of node and composite actions, bad file commands, shells, timeouts', 'pq2, pq4, comment on #872'),
 ('pq-sem3', 'PATH order, masks, stop-commands, `__run_N`, `steps.*` order, remote node action with pre and post, surrogate', 'pq2, pq5, pq7'),
 ('pq-sem4', 'composite context while two composites run, same action three times in `parallel:`, call outputs and masks, killed server, daemon, queued steps', 'pq3; daemon that holds the output: known, #871/#944'),
 ('pq-sem5', 'annotation limit, two uploads of one artifact name, two saves of one cache key, multi-line env, PATH in GITHUB_ENV', 'pq8'),
 ('pq-sem6', 'timeout texts', 'comment on #872'),
 ('pq-real2', 'python and node servers, called matrix workflow, readiness composite, planted test bug, artifacts and cache in the background; `--isolate --parallel 4`', 'equal; leg names of a called matrix: known, pg1'),
 ('pq-real3', '`parallel:` checkout, setup-node, setup-python, then `npm ci` and venv in parallel; `--isolate --parallel 2`', 'equal'),
] + [(f['fx'], f['key'], 'differs') for f, _ in F]

json.dump([f for f, _ in F], open(os.path.join(D, 'issues-pq.json'), 'w'), indent=1, ensure_ascii=False)
for n, t in C.items(): open(os.path.join(D, f'pq_c{n}.md'), 'w').write(t)
o = ["""# PQ: background steps, the open points of round PB, lci main e0abca6

Linux only (Ubuntu 24.04 host). Every expected value is measured on GitHub. `findings/pq_write.py` writes this file, `issues-pq.json` and
`pq_c<N>.md`. Causes on the GitHub side come from the source of actions/runner (`BackgroundStepCoordinator`, `StepsRunner`, `ExecutionContext`).
"""]
for f, dup in F:
    o.append(f"\n## {f['key'][2:]}. {f['title']}\n\n- Key {f['key']}. OS: linux.\n- Duplicate check: {dup}\n\n{f['body']}")
o.append('\n## Fixtures\n\n| fixture | purpose | linux | GitHub runs |\n|---|---|---|---|\n')
for fx, p, r in T:
    u = [x['url'].split('/')[-1] for x in json.load(open(os.path.join(R, 'out', fx, 'gh.json')))['runs']]
    o.append(f"| `{fx}` | {p} | {r} | {', '.join(u)} |\n")
o.append("""
## Comment candidates

- #868 (`pq_c868.md`): the same after a fail-fast cancel and a concurrency cancel.
- #872 (`pq_c872.md`): two more timeout texts.

## Checked, equal to GitHub

- Cancel by fail-fast, job timeout and concurrency: states, outputs and env of the background steps, traps, node posts, processes gone, `needs` of the next job.
- File commands: outputs, env and path of queued, failed and timed-out steps, multi-line env, `PATH=` in GITHUB_ENV together with GITHUB_PATH, foreground and background writes of one name, bad lines, NODE_OPTIONS.
- Problem matchers added or removed while other steps run, stop-commands, masks, 10 notices per step, `GITHUB_ACTION` numbers, order of `steps.*`.
- Composites: `github.action_path`, inputs, inner step ids and outputs while two composites or three uses of one action run at the same time.
- Node actions with pre, main and post in the background, `cancel:` of a node action with a SIGINT handler, posts with `success()`/`failure()`.
- Shells (python, sh, perl, unknown), `defaults.run.working-directory`, a background server killed by TERM, KILL or INT, a daemon with redirected output, job `continue-on-error`.
- Two uploads of one artifact name (one fails), two saves of one cache key.

## lci only (compared with a fresh lci run that itself matches GitHub)

- Leg cache and `task_cache`: a hit gives the outputs, annotations and `needs` values of a leg with background, cancelled and tolerated steps; a leg with a background cache or upload step is not cached.
- `--failed` runs a job again that failed at its implicit wait. `--isolate` gives the same results. `lci logs` and `lci trace` have the right numbers, times and logs.
- `reuse: [npm-ci]` with `npm ci` in the background: reused in the second run, run again after `node_modules` was removed.
- Ctrl-C during background steps, one of which ignores INT and TERM: exit 130 after 10 s, no process left, all steps `cancelled:interrupted`.
- 3 legs with 60 steps each, `--parallel 3`, six runs: no crash, no lost env, path or output.

## Not verified

- Implicit wait during a fail-fast cancel: in `pq-cancel` `ff_impl` the sibling was already done, so nothing was cancelled. PB has the job timeout.
- Order of the step summaries (GitHub does not give them out), a cancel by a user, `lci watch`.
- pq2: what a cancel of a composite does when its inner step is a node action.
- Nothing was tested on Windows or WSL.

## Auxiliary branches to delete

`fx/pq-lib` (remote action of `pq-sem3`), `fx/pq-sem1` (YAML error of mine, now `pq-sem2`), `fx/pq-real` (steps without id, lci stops with #859; now
`pq-real2`), `fx/pq-min-queued` (`extra` could take a slot in lci, #870; now `pq-min-queued2`). Remote deletes are refused on this host.
""")
open(os.path.join(D, 'pq.md'), 'w').write(''.join(o))
