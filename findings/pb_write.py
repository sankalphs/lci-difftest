#!/usr/bin/env python3
"""Writes findings/pb.md and findings/issues-pb.json from one list of findings."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RUN = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
F = []


def add(key, fx, title, wf, exp, act, cause, extra='', runs='', dup=''):
    F.append(dict(key=key, fx=fx, title=title, wf=wf.strip('\n'), exp=exp.strip(), act=act.strip(), cause=cause.strip(),
                  extra=extra.strip(), dup=dup.strip()))


add('pb1', 'pb-min-noid',
    'lci crashes (nil pointer panic) at `wait-all:` or the end of a `parallel:` group when a background step without an `id:` still runs',
    '''
on: push
jobs:
  parallel:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - run: sleep 1; echo "DIFF::a=ran"
          - run: sleep 1; echo "DIFF::b=ran"
      - run: echo "DIFF::after=ran"
# second file: `- background: true` / `run: sleep 2` (no id), then `- wait-all:`
''',
    f'both workflows are green: {RUN}51239773584 and {RUN}51239773626.',
    '''the whole lci process dies with exit code 2 and an empty stdout (no JSON, no result of the other jobs and workflows of the run):

```
panic: runtime error: invalid memory address or nil pointer dereference
[signal SIGSEGV: segmentation violation code=0x1 addr=0x18 pc=0x941762]
github.com/sankalphs/lci/internal/runner.bgName(...)
        internal/runner/background.go:210
github.com/sankalphs/lci/internal/runner.(*run).control(...)
        internal/runner/background.go:241
github.com/sankalphs/lci/internal/runner.(*run).runLeg(...)
        internal/runner/leg.go:385
```

Four of four runs of this fixture crashed. This is the form of the `parallel:` example in GitHub's docs (named steps without ids).''',
    '`internal/runner/background.go:control` prints `Wait for background step <name>` before `mergeBackground`; for a step without id `bgName` reads `b.sr.Name`, and `b.sr` is nil until the step has ended. A step that already ended does not crash, so a test with quick steps can pass. `b.lr.res`/`b.ps` or the slot result has the name.',
    'With an `id:` on every background step the same workflows run (pb-sem4).')

add('pb2', 'pb-min-accept',
    'Background steps: lci accepts `continue-on-error:` on a `wait:`, `wait-all:` or `cancel:` step, `parallel: []` and `wait: []`; GitHub refuses each file (false green)',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: echo a}
      - {wait: a, continue-on-error: true}
      - run: echo "DIFF::ran=yes"
# one file per form; instead of the wait step: {wait-all: true, continue-on-error: true},
# {cancel: a, continue-on-error: true}, `parallel: []`, `wait: []`; control: `wait: a`
''',
    f'''each file fails on the push with 0 jobs; the control file runs:

| step | GitHub run |
|---|---|
| `wait: a` + `continue-on-error: true` | {RUN}51241073538 (`failure`, 0 jobs) |
| `wait-all: true` + `continue-on-error: true` | {RUN}51241070369 (`failure`, 0 jobs) |
| `cancel: a` + `continue-on-error: true` | {RUN}51241071997 (`failure`, 0 jobs) |
| `parallel: []` | {RUN}51241068541 (`failure`, 0 jobs) |
| `wait: []` | {RUN}51241075622 (`startup_failure`, 0 jobs) |
| control `wait: a` | {RUN}51241075673 (`success`) |

The same for `continue-on-error: false` ({RUN}51239577944) and `continue-on-error: ${{{{ true }}}}` ({RUN}51238961115, bare `wait-all:` {RUN}51239574407).''',
    '`lci plan` and `lci run` accept all six files and every job is green.',
    '`internal/act/schema/workflow_schema.json`: `wait-step`, `wait-all-step` and `cancel-step` list `continue-on-error` (copied from actions/languageservices, which does not match the server here); `parallel-steps` has no non-empty rule. `internal/workflow/steps.go` `parallel` returns nil for an empty group and `control` accepts an empty target list. ADR 0196 ("`continue-on-error` of the wait step applies") and the docs sentence on `wait-all` + `continue-on-error` do not hold on GitHub.',
    'The runner source agrees: control steps get a constant `ContinueOnError = false` (`JobExtensionRunner.cs`). The annotation text of the refused files was not read (the run page is not reachable from this host; the API gives no annotation for a run without jobs). Wider set of 109 forms: `pb-bad1`, `pb-bad2`, `pb-bad3`, driver `findings/pb_gen.py`.')

add('pb3', 'pb-min-parbg',
    'Background steps: lci refuses files that GitHub runs: `background:` on a member of a `parallel:` group, and `wait:`/`cancel:` ids in another case or with blanks around them',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - {id: a, background: true, run: 'sleep 3; echo x > "$RUNNER_TEMP/a"'}
          - {id: b, background: false, run: 'sleep 3; echo x > "$RUNNER_TEMP/b"'}
          - {id: c, run: 'sleep 1; ls "$RUNNER_TEMP"'}
      - run: echo "DIFF::end=${{ steps.a.outcome }} ${{ steps.b.outcome }} ${{ steps.c.outcome }}"
# fixture pb-min-case: background step `id: srv`, then `wait: SRV`, `wait: ' srv '`, `cancel: SRV`
''',
    f'''- `parallel:` members with `background: true` or `false` are accepted and all run at the same time, green: {RUN}51241074127 (step c does not see the files of a and b after 1 s). Also {RUN}51238995177 and {RUN}51238995020.
- `wait: SRV`, `wait: ' srv '`, `wait: [A]`, `cancel: SRV`, `cancel: ' a '` are accepted: {RUN}51239779541 (`pb-min-case`), {RUN}51239581977, {RUN}51239582001.
  The blanks are trimmed (`wait: ' srv '` waits). The other case passes the check but matches no step at run time: `wait: SRV` returns at once (`steps.srv.outcome` is still empty after it) and `cancel: SRV` stops nothing (the 20 s step ends `success`).''',
    '''`config.workflow_invalid`, exit 2, no job runs:
- `par.yml:8: 'background' is not allowed inside a parallel block. Steps in a parallel block are automatically run as background steps.`
- `case.yml:13: Step references unknown step ID 'SRV'`; the same for `' a '`.''',
    '`internal/workflow/steps.go`: `add` refuses `background` in a parallel group (rule of the languageservices converter, not of the server); `control` looks the id up in `sc.ids` with its exact text (no trim, case-sensitive). A `wait:` on another case should load; a note that it waits for nothing would help the user.')

add('pb4', 'pb-min-ctlid',
    '`steps.<id>` of a `wait:`, `wait-all:` or `cancel:` step is empty on GitHub; lci gives it outcome and conclusion, so `if: steps.w.outcome == ...` decides otherwise',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'exit 0'}
      - {id: w, wait: a}
      - {id: c, cancel: a}
      - {id: wa, wait-all: true}
      - run: echo "DIFF::w=[${{ steps.w.outcome }}/${{ steps.w.conclusion }}]"
      - if: steps.w.outcome == 'success'
        run: echo "DIFF::if_success=ran"
      - if: steps.w.conclusion != 'success'
        run: echo "DIFF::if_not_success=ran"
''',
    f'`w=[/]`, `steps.c == null` and `steps.wa == null` are true, `if_success` is skipped, `if_not_success` runs: {RUN}51241079863. After a failed wait the outcome is empty too ({RUN}51239767080, job `j_double_wait_fail`).',
    '`w=[success/success]`, `if_success` runs, `if_not_success` is skipped. After a failed wait lci gives `failure`.',
    '`internal/runner/leg.go` (step loop): after `r.control` the result is stored with `lr.ctx.Steps[ps.ID] = stepContext(...)` as for a normal step. GitHub keeps no steps context entry for a control step.',
    'Effect: a report step such as `if: steps.w.outcome == \'failure\'` works in lci and never runs on GitHub.')

add('pb5', 'pb-min-skipped',
    'A skipped background step (`if:` false, also in a `parallel:` group) has no `steps.<id>` entry on GitHub, also after its wait; lci gives outcome `skipped`',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: fg, if: false, run: echo no}
      - {id: bg, if: false, background: true, run: echo no}
      - wait: bg
      - run: echo "DIFF::o=fg[${{ steps.fg.outcome }}] bg[${{ steps.bg.outcome }}] null=${{ steps.bg == null }}"
      - if: steps.bg.outcome == 'skipped'
        run: echo "DIFF::fallback=ran"
      - if: steps.bg.conclusion != 'skipped'
        run: echo "DIFF::use_result=ran"
''',
    f'`fg[skipped] bg[] null=true`; `fallback` is skipped, `use_result` runs: {RUN}51241085873. Job `par` of the same run: a skipped member of a `parallel:` group gives `[]`.',
    '`fg[skipped] bg[skipped] null=false`; `fallback` runs, `use_result` is skipped; `par` gives `[skipped]`.',
    '`internal/runner/background.go:mergeBackground` stores `stepContext` for every result. On GitHub a step that is skipped is completed before it reaches the background coordinator, and its deferred outcome is never written to the steps context. The same holds for a background step that is skipped after an earlier failure.')

add('pb6', 'pb-min-waitcancel',
    'Wait after `cancel:`: a `wait:` that includes a cancelled step ends `cancelled` and the job goes on even when another awaited step failed; `wait-all:` ignores a step that a `cancel:` already took. lci fails the wait and skips the next steps',
    '''
on: push
jobs:
  cancelled_and_failed:
    runs-on: ubuntu-latest
    steps:
      - {id: srv, background: true, run: 'exec sleep 60'}
      - {id: bad, background: true, run: exit 4}
      - run: sleep 2
      - cancel: srv
      - wait: [srv, bad]
      - run: echo "DIFF::next=ran ${{ job.status }}"
  waitall_after_cancel_of_failed:
    runs-on: ubuntu-latest
    steps:
      - {id: bad, background: true, run: exit 4}
      - run: sleep 2
      - cancel: bad
      - wait-all:
      - run: echo "DIFF::next=ran ${{ job.status }}"
''',
    f'''{RUN}51241091520
- `cancelled_and_failed`: the wait step is `cancelled`, the next step runs (`next=ran success`), the job is red at the end.
- `waitall_after_cancel_of_failed`: `wait-all` is `success`, the next step runs (`next=ran success`), the job is red at the end.
- `wait_cancelled` (only the cancelled step): the wait step is `cancelled`, the job is green.''',
    '''- `cancelled_and_failed`: the wait step is `failure`, the next step is skipped (`skip:previous-failure`).
- `waitall_after_cancel_of_failed`: `wait-all` is `failure`, the next step is skipped.
- `wait_cancelled`: the wait step is `success`.
The job results are the same.''',
    '`internal/runner/background.go:control`: (1) the result of a wait is failure when any target failed; GitHub merges the results of the targets and `cancelled` wins over `failure` (only `failure` changes the job status); (2) a `cancel:` step does not set `b.waited`, so a later `wait-all:` takes the step again; on GitHub a cancelled or waited step is complete for `wait-all`.')

add('pb7', 'pb-min-mergeorder',
    'GITHUB_ENV/GITHUB_PATH of background steps: GitHub merges in the order of the `wait:` list and merges again at a second `wait:`/`cancel:`; lci uses the step order and merges once (another value wins)',
    '''
on: push
jobs:
  wait_order:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'echo "X=a" >> "$GITHUB_ENV"; echo /tmp/pa >> "$GITHUB_PATH"'}
      - {id: b, background: true, run: 'echo "X=b" >> "$GITHUB_ENV"; echo /tmp/pb >> "$GITHUB_PATH"'}
      - wait: [b, a]
      - run: echo "DIFF::x=$X $(echo "$PATH" | cut -f1-2 -d:)"
  second_wait:
    runs-on: ubuntu-latest
    steps:
      - {id: a, background: true, run: 'echo "X=a" >> "$GITHUB_ENV"; echo /tmp/pa >> "$GITHUB_PATH"'}
      - wait: a
      - run: echo "X=fg" >> "$GITHUB_ENV"; echo /tmp/pfg >> "$GITHUB_PATH"
      - wait: a
      - run: echo "DIFF::x2=$X $(echo "$PATH" | cut -f1-2 -d:)"
''',
    f'''{RUN}51241870186

| job | GitHub | lci |
|---|---|---|
| `wait_order` | `a /tmp/pa:/tmp/pb` | `b /tmp/pb:/tmp/pa` |
| `second_wait` | `a /tmp/pa:/tmp/pfg` | `fg /tmp/pfg:/tmp/pa` |
| `cancel_after_wait` (`wait: a`, X=fg, `cancel: a`) | `a` | `fg` |''',
    'see the table; all jobs are green on both sides, the values differ.',
    '`internal/runner/background.go:control` walks `lr.bg` (start order), not `s.TargetSteps`; `mergeBackground` returns at once when `b.merged` is set, GitHub writes the deferred env, path and outputs again at each wait or cancel that names the step.')

add('pb8', 'pb-min-composite',
    'Background composite action: GITHUB_ENV, GITHUB_PATH and outputs reach the job at once on GitHub (no wait), and its inner steps see later writes of the job; lci holds both back until the wait',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: comp, background: true, uses: ./act}   # step 1 writes TOOL_HOME, a path and output v; then waits for a file
      - run: for i in $(seq 60); do [ -f "$RUNNER_TEMP/one" ] && break; sleep 0.5; done; sleep 1
      - run: |
          echo "DIFF::before_wait=env[$TOOL_HOME] path[$(echo "$PATH" | grep -c /tmp/comppath)]"
          echo "FG=yes" >> "$GITHUB_ENV"
      - run: touch "$RUNNER_TEMP/go"; sleep 4      # the last inner step prints $FG
      - run: echo "DIFF::done_before_wait=out[${{ steps.comp.outputs.v }}] outcome[${{ steps.comp.outcome }}]"
      - wait: comp
''',
    f'`before_wait=env[set] path[1]`, `inner_sees_fg=[yes]`, `done_before_wait=out[comp] outcome[]`: {RUN}51241104268.',
    '`before_wait=env[] path[0]`, `inner_sees_fg=[]`, `done_before_wait=out[] outcome[]`. After the wait both sides agree.',
    '`internal/runner/background.go:forBackground` gives the composite action a private copy of the leg env, paths and steps. On GitHub only the direct writes of a background step are deferred; the inner steps of a composite action write to the job env and path, and the composite outputs go to the steps context when the action ends. The docs say that these are only available after a wait, so the GitHub behavior may change.',
    'JS actions and `run:` steps in the background are deferred on both sides (pb-sem3, jobs `h3_env_fg`, `o_js_posts`).')

add('pb9', 'pb-min-experr',
    'An error before a background step starts (expression error in `env:`, `if:` or `run:`, missing `working-directory`) fails the job at once on GitHub and skips the next steps; lci goes on until the wait',
    '''
on: push
jobs:
  env:
    runs-on: ubuntu-latest
    steps:
      - {id: b, background: true, env: {Q: "${{ fromJSON(github.ref) }}"}, run: echo hi}
      - run: echo "DIFF::next=ran"
      - wait: b
  wdir:
    runs-on: ubuntu-latest
    steps:
      - {id: b, background: true, working-directory: nope, run: echo hi}
      - run: echo "DIFF::next=ran"
      - wait: b
# also jobs `if` (if: fromJSON(github.ref)) and `run` (run: echo ${{ fromJSON(github.ref) }})
''',
    f'''{RUN}51241110453: in all four jobs the step after the background step is skipped. The wait step is `success` for `env` and `if` (the step never became a background step; `steps.b.outcome` stays empty, {RUN}51239767080 jobs `m_env_error`, `m2_if_error`) and `failure` for `run` and `wdir`.''',
    'in all four jobs `DIFF::next=ran` (a deploy or publish step would run) and the wait step is `failure`; `steps.b.outcome` is `failure`. The job is red on both sides.',
    '`internal/runner/background.go:startBackground` runs all of `r.step` in the goroutine and nothing looks at the result before the wait. GitHub evaluates `if:` and `env:` before it starts the step and reads a result that is there when the start returns. A process that starts and then fails (`exit 3`) does not change the job before the wait on either side.',
    'Job `with` of the fixture is no evidence (its `path:` is not supported by the checkout shim).')

add('pb10', 'pb-min-always',
    'Job timeout with background steps: GitHub cancels a running background step with `if: always()` and does not start a new one; lci lets both run. The wait step is `cancelled` on GitHub, `success` in lci',
    '''
on: push
jobs:
  running:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - {id: al, background: true, if: always(), run: 'exec sleep 75'}
      - wait: al
      - if: always()
        run: echo "DIFF::al=${{ steps.al.outcome }}"
  after:
    runs-on: ubuntu-latest
    timeout-minutes: 1
    steps:
      - run: exec sleep 100
      - {id: al, background: true, if: always(), run: 'echo "DIFF::cleanup=ran"'}
      - wait: al
''',
    f'''{RUN}51241115582 (both jobs `cancelled`)
- `running`: the background step is `cancelled` at the timeout, the wait step is `cancelled`, `al=cancelled`.
- `after`: the cleanup step never runs (no log, conclusion null in the API); the wait step is `success`.''',
    '''both jobs `cancelled:timeout`, but
- `running`: the step runs to its end (75 s), step and wait are `success`, `al=success`;
- `after`: `DIFF::cleanup=ran`.''',
    '`internal/runner/background.go:startBackground` derives the context of the step from `lr.afterCancel` and `r.step` then applies the foreground rule (an `always()` step survives the cancel). On GitHub a background step is linked to the job token, whatever its `if:` is; only a foreground step is checked again. `control` reports success for a wait that the job timeout interrupts.',
    'Not tested: a cancel by a user or by a concurrency group (same token on GitHub).')

add('pb11', 'pb-min-posts',
    'Post steps of background actions run in another order: GitHub uses the reverse start order, lci registers the post when the step is merged',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - {id: a, name: A, background: true, uses: ./js, with: {name: A, secs: 3}}
      - {id: b, name: B, uses: ./js, with: {name: B, secs: 0}}
      - wait: a
''',
    f'`Post B`, `Post A` (then `Post Run actions/checkout@v4`), marker `order=BA`: {RUN}51241122548. With A and C in the background and B between them: C, B, A ({RUN}51239767080, job `o_js_posts`).',
    '`Post A`, `Post B`, marker `order=AB`; the wider case gives C, A, B.',
    '`internal/runner/background.go:mergeBackground` appends the posts of the step to `lr.posts` at the wait. GitHub pushes the post of an action before its main script starts (`ActionRunner.RunAsync`). #199 fixed the same rule for foreground steps.',
    'Effect: a post that needs the state of an action started earlier (login/logout, cache save, server stop) sees another order.')

add('pb12', 'pb-min-slots',
    'More than 10 background steps: lci gives the 10 slots in random order, so steps 11-14 can start before steps 1-10; GitHub starts them in step order',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - {id: s1, background: true, run: sleep 5}      # s1 .. s10 the same
      # ...
      - {id: s11, background: true, run: 'echo -n "11 " >> "$RUNNER_TEMP/order"; sleep 2'}   # s11 .. s14
      - run: sleep 2; echo "DIFF::early=[$(cat "$RUNNER_TEMP/order" 2>/dev/null)]"
      - wait-all:
''',
    f'`early=[]`: steps 11-14 start when the first ten end: {RUN}51241127923. Also {RUN}51239767080 (job `p_slots`: step 11 starts 6 s after steps 1-10).',
    '`early=[11 14 12 13 ]`. Start times (s) of steps 1-14 in three more runs: steps 6, 7, 9 at 2.1 and 13 at 5.0; step 10 at 2.1, 11, 13, 14 at 5.0; step 10 at 2.0, 11-13 at 5.0, 14 at 0.0. Each run differs.',
    '`internal/runner/background.go:startBackground`: every goroutine sends to `lr.bgSlots` itself, so the Go scheduler decides who gets a slot (the newest goroutine often runs first). Take the slot (or a ticket) in the leg loop, in step order.',
    'Effect: with 11 or more background steps the server that is declared first can wait for a slot while the last step already runs; results change from run to run.')

add('pb13', 'pb-min-cancelsig',
    '(low) `cancel:` of a bash step whose child does not end on SIGINT: after the 7.5 s grace GitHub drops the outputs and env it wrote and goes on while the process still lives; lci waits for its end and keeps them',
    '''
on: push
jobs:
  server:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - id: srv
        background: true
        run: |
          echo "url=http://127.0.0.1:18791" >> "$GITHUB_OUTPUT"
          echo "SRV=1" >> "$GITHUB_ENV"
          python3 srv.py
      - run: for i in $(seq 50); do [ -f "$RUNNER_TEMP/up" ] && break; sleep 0.2; done
      - cancel: srv
      - run: echo "DIFF::out=[${{ steps.srv.outputs.url }}] env=[$SRV] ${{ steps.srv.outcome }}"
''',
    f'`out=[] env=[] cancelled`: {RUN}51241140448. In `pb-real` a server started this way still answers right after the cancel step (`down={{"sum": 0}}`): {RUN}51241062537.',
    '`out=[http://127.0.0.1:18791] env=[1] cancelled`; the server is down after the cancel step.',
    '`internal/runner/background.go:control` waits without a limit for the end of the step (`mergeBackground`) and merges its files. On GitHub the cancel step waits 7.5 s, marks the step cancelled and merges what is there; the file commands are read only when the process has ended (SIGKILL comes later). By the runner source a later `wait:` of the step brings the values (not measured).',
    'Same on both sides: the cancel takes 7.5 s or more, SIGINT and SIGTERM reach only bash (the Python child sees no signal), a `trap ... INT` that exits keeps its outputs and env (pb-sem4, job `a_trap`). A real workflow that needs the port or the files of the server right after `cancel:` is red on GitHub and green in lci.')

add('pb14', 'pb-min-names',
    '(low) Step names of background control steps: `Parallel group` (lci `Wait for parallel steps`), no expression evaluation in the name of a wait step, no `Wait for all background steps` step, another timeout message',
    '''
on: push
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - parallel:
          - {id: p, run: echo p}
      - name: join ${{ github.event_name }}
        wait: p
      - {id: t, background: true, run: echo tail}
''',
    f'''step list of {RUN}51241134167: `Run echo p`, `Parallel group`, `format('join {{0}}', github.event_name)`, `Run echo tail`, `Wait for all background steps`. The last step is added when a background step has no wait, wait-all or cancel; it is red when such a step failed ({RUN}51239767080, job `l_implicit_fail`).
Annotation of a background step that times out: `The background step 'Run sleep 200' has timed out after 1 minutes.` (same run, job `g_timeout`).''',
    '`Run echo p`, `Wait for parallel steps`, `join push`, `Run echo tail`; no step for the implicit wait (a job that fails there has no red wait step); annotation `The action \'Run sleep 200\' has timed out after 1 minutes.`',
    '`internal/workflow/types.go` `ParallelWaitName`; `internal/runner/background.go:waitAllBackground` writes no step result; `internal/runner/annotation.go`/`step.go` for the timeout text. Display only.')

VER = 'lci main e0abca6, Linux (Ubuntu 24.04). lci 5b2d0a9 refuses background steps, so this is not a regression.'


def repro(f):
    return (f"```sh\n# in a checkout of sankalphs/lci-difftest\npython3 harness/linux_host.py all {f['fx']}   # pushes fx/{f['fx']}, runs lci, compares\n"
            f"# or by hand\ngit clone -q -b fx/{f['fx']} https://github.com/sankalphs/lci-difftest.git r && cd r\n"
            f"git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{f['fx']}\nlci run --json --os-policy strict --no-cache\n```")


def body(f):
    s = [f"Background steps (#701, ADR 0196). Minimal workflow (fixture `{f['fx']}`):", '', '```yaml', f['wf'], '```', '',
         '**Expected (GitHub):** ' + f['exp'], '', '**Actual (lci):** ' + f['act'], '', '**Likely cause:** ' + f['cause'], '']
    if f['extra']:
        s += [f['extra'], '']
    return '\n'.join(s + ['**Repro**', '', repro(f), '', '**Versions:** ' + VER])


def label(f):
    return 'bug'


json.dump([{'key': f['key'], 'fx': f['fx'], 'title': f['title'], 'body': body(f), 'label': label(f)} for f in F],
          open(os.path.join(R, 'findings', 'issues-pb.json'), 'w'), indent=1, ensure_ascii=False)
o = [open(os.path.join(R, 'findings', 'pb_head.txt')).read().rstrip(), '']
for i, f in enumerate(F, 1):
    o += [f"## {i}. {f['title']}", '', f"- Key {f['key']}. OS: linux. {VER}", '- Duplicate check: no issue or PR on sankalphs/lci covers it (only #701, closed, asks for the feature).',
          '', body(f).split('\n', 1)[1].split('**Versions:**')[0].strip(), '']
o.append(open(os.path.join(R, 'findings', 'pb_tail.txt')).read())
open(os.path.join(R, 'findings', 'pb.md'), 'w').write('\n'.join(o))
print(len(F))
