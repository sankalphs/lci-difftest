# UJ: actions/github-script and the @actions/github context (callee, composite, matrix, dispatch, event file, io/exec)

lci 0.0.0-dev+5b2d0a9 (Windows host and WSL Ubuntu-26.04). `.lci.yml` `remote_actions: true`, `--parallel 1`.
Already covered by others (not repeated): VU (toolkit context, posts, glob, dispatch payload), WZ (github-script
inputs, encodings, exits, require, retries/previews/user-agent, numbering #490/#491), ZX (v7 push context,
io.which/exec/addPath), ZD (empty token), WI (@actions/core surface).

No new bugs. Every diff is a known issue, an ADR gap or my own marker error (see Ruled out).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| uj-ctx (first try) | not run: my YAML error (`script: require(...)({ context, tag: 'x' })` is a plain scalar with `: `); lci refuses the file, GitHub fails it too | same | https://github.com/sankalphs/lci-difftest/actions/runs/48232835658 |
| uj-ctx2 (push) | known diffs only: `*_action` of local action without id (#130), composite inner ids (#33), `*_actor` / `*_pl_sender` (ADR 0085), `token` job (ADR 0034 empty token), exit-code lists (harness noise) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48232989752 |
| uj-ctx2--d1 (workflow_dispatch, `flag=true`, `word="a b"`, via `harness/q_dispatch.py`) | only the `token` job diff (ADR 0034) and harness noise | same | https://github.com/sankalphs/lci-difftest/actions/runs/48233177403 |
| uj-io | `GITHUB_RETENTION_DAYS` from `core.exportVariable` wins in lci (unset runner var, #58 comment / #94); `run_env` run id (my marker printed a run id) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48233363907 |
| uj-mutc | MATCH | MATCH | https://github.com/sankalphs/lci-difftest/actions/runs/48233582522 |

Logs: `findings/out_uj_1.log` (uj-ctx2 push), `out_uj_2.log` (uj-ctx2 dispatch), `out_uj_3.log` (uj-io),
`out_uj_4.log` (uj-mutc).

## Comment candidates

None.

## Notes

- The dispatch helper needs `run-name: q ${{ inputs.case || 'push' }}` and a `case` input; uj-ctx2/main.yml has
  both and also runs on push (cases in `fixtures/uj-ctx2/cases.json`).
- On the dispatch run, the reusable callee sees the dispatch payload (`k8_pl_inputs`) the same way on both sides.
- uj-mutc on GitHub: a changed event file is back to the original content at the next step, also between inner
  composite steps (`c_after1=''`, `c_after_node=''`), for a node action main and post, and for github-script.
  `c_after_del` / `j_after_comp` print `missing`, but that marker is ambiguous: `missing` also prints when the file
  exists and has no `uj_` key (the failed grep takes the `||` branch). The `jrd` node action reads the file with
  `readFileSync` and succeeds, so the file exists again at that step. lci 5b2d0a9 gives the same values on both hosts.
  Deletion is Sathvikar01/lci#806 (closed); not retested here.

- Left behind: branches `fx/uj-ctx` (broken first try, no fixture folder now), `fx/uj-ctx2`, `fx/uj-io`,
  `fx/uj-mutc`; folders `fixtures/uj-ctx2` (628 KB), `uj-mutc` (622 KB, both hold the 0.6 MB toolkit bundle),
  `uj-io` (13 KB); `out/uj-ctx` (15 KB), `out/uj-ctx2` (246 KB), `out/uj-ctx2--d1` (251 KB), `out/uj-io` (82 KB),
  `out/uj-mutc` (59 KB). Work clones (Windows and WSL) and scratch files are deleted; no `ujio` temp dir is left.

## Checked and matching

uj-ctx2 (push and workflow_dispatch), both hosts; github-script v7 and v8, a local node24 action that bundles
`@actions/github` (`.github/actions/tk/tk.cjs`, copied from vu-tk) with a post, a local composite, a local reusable
callee:
- `context.eventName`, `sha`, `ref`, `workflow`, `job`, `runAttempt` (`undefined` in github-script v7 and v8, `1` in
  the bundled @actions/github 9), `runNumber`/`runId` types, `apiUrl`/`serverUrl`/`graphqlUrl`, `repo`, `issue`.
- Payload key set: push `ref,before,after,head_commit,repository,pusher,commits,compare,created,deleted,forced,base_ref`;
  dispatch only `ref,repository,inputs,workflow`. Also `repository.full_name`, `head_commit.id`, `after`, `before`
  (`zero` on the new branch), `pusher` keys (`email+name`), dispatch `inputs` (sorted pairs
  `case=d1, flag="true", word="a b"`), also in the callee.
- `GITHUB_WORKFLOW_REF` (caller file in the callee: `.github/workflows/main.yml@refs/heads/...`), `GITHUB_WORKFLOW_SHA`.
- `context.action` / `GITHUB_ACTION`: step id (`gs8`, `l1`, `kl`), `__run_2`, `__actions_github-script`,
  `__actions_github-script_2`; in the callee job (numbering starts again: `__actions_github-script`, `__run`); in a
  second job; the post of a local action with id.
- In the callee: `context.workflow` = caller name `UJ ctx`, `context.job` = `inner`, `GITHUB_JOB`, `github.job`.
- Returned object read with `fromJSON(steps.gs8.outputs.result).job/wf/action`.
- Matrix job with `name:`: `context.job` is the job id.
- Event file changed by a step: the same step sees the change; the next step, `${{ github.event.* }}`, the next
  github-script `context.payload` and the post of an earlier local action do not. A later job (`fresh`) does not.
- Planted red job (thrown error) and `if: always()` step `job.status`.

uj-io (github-script v8), both hosts:
- `io.mkdirP`, `io.cp` recursive and `copySourceDirectory: false`, `io.cp` of a dir without `recursive` (error text),
  `io.mv`, `io.rmRF`, `io.which('git', true)`, `io.which` of a missing tool (`""`) and its `check` error text.
- `core.addPath` then `io.which` and `exec` of a `.cmd` (Windows) / sh script (Linux) in the same step, and from the
  next run step.
- `exec.getExecOutput` with `input` (stdin), `cwd`, `env`, `ignoreReturnCode`; `exec.exec` failure message.
- `glob.create` with a `!` pattern.
- `core.exportVariable` of GITHUB_REPOSITORY, GITHUB_API_URL, GITHUB_SERVER_URL, GITHUB_GRAPHQL_URL, GITHUB_RUN_ID,
  GITHUB_RUN_NUMBER, GITHUB_RUN_ATTEMPT, GITHUB_WORKFLOW, GITHUB_JOB, GITHUB_EVENT_PATH, GITHUB_REPOSITORY_OWNER,
  GITHUB_WORKFLOW_REF: the runner value wins in the next run step and in the next github-script `context` (repo,
  URLs, run numbers, workflow, job, payload), and the octokit `baseUrl`. A plain variable passes.
- Planted: `exec.exec` failure under `continue-on-error` (outcome failure, earlier `setOutput` kept); a synchronous
  `Promise.reject` before `return` (outcome and `result` output).

uj-mutc, both hosts: event file changed or deleted by job steps, by inner composite steps (pwsh, bash, node action
main), read by inner steps, a node action main and post, github-script.

## Ruled out

- `a_action`, `a_env_action`, `apost_action`, `m0_*action` (local node action without id): GitHub `__self`, lci
  `undefined`. #130 (closed).
- `cg_action`, `cl_action`, `clpost_action`, `crun_action` (steps inside a composite): GitHub gives the composite step
  id `comp`; lci gives the inner id or `__run_3` / `__actions_github-script_3`. #33 (closed).
- `*_actor` (`context.actor` unset) and `*_pl_sender` (no `sender`): ADR 0085 (no `--hosted` token).
- `token` job: github-script with the default `github-token` fails in lci before the script runs (`t_ran` not
  printed, outcome `failure`), and passes on GitHub. I did not keep the lci error text (the work clone is deleted). ADR 0034 / ZD gap; lci reports a red step, not a false green (#272 covers the silent missing secret).
- `x_ret` / `run_env` `GITHUB_RETENTION_DAYS`: lci does not set it, so `exportVariable` wins (GitHub keeps `90`). #58
  comment (unset runner vars are user-settable) and #94 (YD).
- `main.yml/call: only in lci`: lci lists the caller job of a reusable call; GitHub shows only `call / inner (...)`.
  Harness pairing, no result difference.
- Exit-code list diffs (`GitHub=[] lci=[1]`) for failed node actions: harness noise (i.md).
