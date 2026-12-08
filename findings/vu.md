# VU: actions/github-script and the @actions toolkit as JavaScript actions see it

lci 0.0.0-dev+5b2d0a9 (Windows host and WSL Ubuntu-26.04). `.lci.yml` `remote_actions: true`, `--parallel 1`.
Toolkit in fixtures: `@actions/core` 3.0.1, `@actions/github` 9.1.1, `@actions/glob` 0.7.0, `@actions/exec` 3.0.0,
`@actions/io` 3.0.2 (all ESM now), bundled with esbuild into one minified CJS file
(`fixtures/vu-*/.github/actions/tk/tk.cjs`, 0.6 MB).
Already covered by others (not repeated): WI (core inputs/outputs/env/path/secret/state/summary/isDebug/getIDToken/
toPlatformPath), WZ (github-script context, encodings, exits, require, octokit defaults), ZX (github-script v7 push
context, dummy-token 401), ZD (empty default token), YS/YG (pre/post lifecycle, state, post-if), XQ (dispatch context).

No new bugs. All diffs are known issues or documented design (see Ruled out).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vu-tk (life.yml, probe.yml, gs.yml) | 3 marker diffs: `ctx_action` (#130), `orch`/`ua_orch` (#58 comment) | same 3 | https://github.com/sankalphs/lci-difftest/actions/runs/48115581645, https://github.com/sankalphs/lci-difftest/actions/runs/48115581558, https://github.com/sankalphs/lci-difftest/actions/runs/48115581969 |
| vu-disp (push) | `g_keys`/`l_keys`: no `sender` (ADR 0085) | same | https://github.com/sankalphs/lci-difftest/actions/runs/48116648918 |
| vu-disp--dflt (workflow_dispatch, no inputs) | same `sender` diff only | same | https://github.com/sankalphs/lci-difftest/actions/runs/48116836410 |
| vu-disp--set (workflow_dispatch, flag/n/pick/txt set) | same `sender` diff only | same | https://github.com/sankalphs/lci-difftest/actions/runs/48116837686 |

Logs: `findings/out_vu_1.log` (vu-tk), `out_vu_2.log` (vu-disp push), `out_vu_3.log` (vu-disp dispatch, `harness/q_dispatch.py vu-disp fixtures/vu-disp/cases.json`).

## Comment candidates

- **#58** (optional, low): `ACTIONS_ORCHESTRATION_ID` is already in the #58 comment list (XH). New detail: current
  toolkit versions read it. `@actions/http-client` and `@actions/github` 9.x add `actions_orchestration_id/<id>` to
  the User-Agent of every request when it is set. GitHub sets it (`orch=set`, `ua_orch=true`); lci does not (unset,
  false), both OSes, run https://github.com/sankalphs/lci-difftest/actions/runs/48115581645 (probe.yml). Only the User-Agent changes, so no step result differs.

## Notes

- Annotations (`findings/o_annot_cmp.py vu-tk`): the only diff is the runner-made "Node.js 20 is deprecated" warning
  (#99). The post-step `core.notice` with `title` matches on both OSes.
- The `api_retried` marker depends on timing (retries 2 with `retry-exempt-status-codes: 500`, so 401 is retried).
  It matched (`true` on both). The run sent about 14 dummy-token API calls. Do not loop gs.yml.
- Exit-code list diffs (`GitHub=[] lci=[1]`) for jobs with a planted failed node action: harness noise (i.md).

## Checked and matching

vu-tk/life.yml (local node24 action with main and post, three instances a, b, f, plus a red job), both OSes:
- The posts run in reverse order (f, b, a). A post sees `GITHUB_ENV` and `GITHUB_PATH` written by an earlier post
  (`postenv_other`, `postpath_other`), by the main steps and by a later run step.
- `core.setSecret` in a post masks the value in later posts. Masks from main steps and from a run step's
  `::add-mask::` apply in the posts.
- State: `getState` in a post reads its own main state, including a multi-line value. A `saveState` in another post is
  not seen (`""`).
- `GITHUB_OUTPUT`, `GITHUB_ENV`, `GITHUB_PATH`, `GITHUB_STATE` and `GITHUB_STEP_SUMMARY` exist and are empty at post
  start. `core.summary.write()` in a post succeeds. `GITHUB_ACTION` in a post is the step id.
- `setOutput` in a post is not in `steps.<id>.outputs`. A main that calls `setFailed` under `continue-on-error`
  keeps its outputs (`failure/main-f`), and its post still runs and sees its state.
- Red job: a failed main without `continue-on-error` fails the job. The post runs, and the `if: always()` step sees
  `failure/main-r`.

vu-tk/probe.yml (local node20 action, run on node 24 on both sides), both OSes:
- `@actions/github` 9 `context`: eventName, sha, ref, workflow, job, `runAttempt` (1), runNumber/runId types,
  apiUrl/serverUrl/graphqlUrl, repo, issue. Push payload `ref`, `after`, `head_commit.id`, `created`/`deleted`/
  `forced`/`base_ref`, repository full_name/name/owner.login. `getOctokit` baseUrl.
- `git status --porcelain --untracked-files=all --ignored` is empty after checkout. The workspace top-level entries
  match.
- `@actions/glob` 0.7.0 on a runtime tree with hidden files, a dir symlink (Linux) or junction (Windows) and a broken
  link: default, `followSymbolicLinks: false`, `omitBrokenSymbolicLinks: false` (error text), `implicitDescendants:
  false`, `matchDirectories: false`, `!` patterns, `excludeHiddenFiles: true`, `./` prefix, trailing `/`.
  `glob.hashFiles` with and without follow and with an explicit workspace root (which skips the root dir). The
  `${{ hashFiles() }}` expression for the same patterns (`expr_hash1`) matches between GitHub and lci. It differs
  from `glob.hashFiles` (`hash1`) on both sides: the toolkit call follows the link by default, and the expression
  does not.
- A planted unknown mode (`setFailed`) under `continue-on-error`: outcome `failure` on both.

vu-tk/gs.yml (github-script v7 and v8), both OSes:
- Dummy token: `github.rest.repos.get` gives 401 `Bad credentials`. With `retries: 2` and
  `retry-exempt-status-codes: 500`, the failed call takes more than 3.5 s on both sides (`api_retried=true`). This
  only suggests that the 401 was retried; I did not count the requests. `github.graphql` gives 401. `exec.getExecOutput('git rev-parse HEAD')` equals `context.sha`.
  The `result` output of a returned object matches.
- A thrown `AggregateError` under `continue-on-error`: outcome `failure`.

vu-disp (push and workflow_dispatch; local toolkit action and github-script v7), both OSes:
- `context.eventName`, `ref`, `workflow`, `job`, `runAttempt`, `issue` (`number` absent). `payload.inputs` keys,
  values and types (all strings: `flag` `"true"`/`"false"`, `n` `"7"`/`"3"`, choice, `" sp "` default kept),
  `payload.ref`, `payload.workflow` (`.github/workflows/vd.yml`), repository full_name.
- A dispatch boolean passed as `with: flag: ${{ inputs.flag }}` reads `core.getBooleanInput` true/false. On push the
  value is `""` and `getBooleanInput` fails on both sides.
- `${{ inputs.flag }}|${{ github.event.inputs.flag }}`. A planted `setFailed` on `flag == 'true'` under
  `continue-on-error`.

## Ruled out

- `ctx_action` (`GITHUB_ACTION` for a local node action without `id:`): GitHub `__self_2`, lci unset. Known as #130.
- `orch` / `ua_orch` (`ACTIONS_ORCHESTRATION_ID` unset in lci): already listed in the #58 comment (xh_c58.md). See
  the comment candidate above.
- `g_keys` / `l_keys`: push and dispatch payloads have no `sender` in lci. ADR 0085 (sender only with `--hosted` and
  a token), already ruled out in ZX (`p_sender_type`).
- "Node.js 20 is deprecated" warning missing: #99 (runner-made annotation). #62 (node20 forced to node 24) is
  closed; lci now runs node20 actions on node 24 and logs a line about it.
- A PATH hijack of the node that runs a JS action (fake `node` on `GITHUB_PATH`): not tested. lci runs node actions
  with an absolute node from its tool cache (`internal/runner/action.go` `actionNode`, ADR 0043). It falls back to
  `node` on PATH only with `toolchains: local` or after a failed download.
