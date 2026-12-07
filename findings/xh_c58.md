Related: runner variables that lci does not set can be set by the user.

- OS: both
- Fixture: `xh-fuzz1` `rsv.yml` (`rj_safe`, `rs_safe`, `rg_safe`) and `rsvw-safe.yml`. Run https://github.com/sankalphs/lci-difftest/actions/runs/47740145665 and https://github.com/sankalphs/lci-difftest/actions/runs/47740145690.
- Each name gets the value `xhuser` at workflow, job, step or GITHUB_ENV level. On GitHub the process sees the runner value. In lci it sees `xhuser`:
  - `GITHUB_HEAD_REF` and `GITHUB_BASE_REF` on push (GitHub empty, #58).
  - `GITHUB_ACTION_REPOSITORY` and `GITHUB_ACTION_REF` in run steps (GitHub empty).
  - `GITHUB_RETENTION_DAYS`.
  - `GITHUB_ACTOR`, `GITHUB_TRIGGERING_ACTOR`, `GITHUB_ACTOR_ID`, `GITHUB_REPOSITORY_ID`, `GITHUB_REPOSITORY_OWNER_ID` (ADR 0032/0085: not set without `--hosted`).
  - `ACTIONS_ORCHESTRATION_ID`.
  - All names that lci sets in `runnerVars` match GitHub: the user value loses for `GITHUB_SHA`, `GITHUB_REF`, `GITHUB_WORKSPACE`, `RUNNER_TEMP` and the others. The user value wins for `CI`, `GITHUB_TOKEN`, `GITHUB_ACTION_PATH` (run step), `RUNNER_DEBUG`, `ImageOS`, `GITHUB_XHFOO`, `RUNNER_XHFOO`, `INPUT_*`, `STATE_*` and the `ACTIONS_*` URLs and tokens, on both sides.
- This is a side effect of known gaps (#58, ADR 0032/0085), not a new cause. A fix for #58 that sets these to `""` also makes the user value lose. Suggest a comment on #58, not a new issue.

lci version: 5b2d0a9 (Windows and WSL).
