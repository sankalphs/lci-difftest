# LV: every workflow example of the official GitHub docs (Linux)

lci main e0abca6, Linux (Ubuntu 24.04). Old baseline 5b2d0a9, and the branch of the open pull request (8d724e6). Source of the examples: `content/actions`, `data/reusables/actions` and `data/variables` of the docs repository. Fixtures `lv-*`; scripts `findings/lv_*.py`; index of the blocks `findings/lv_blocks.json`.

## Result

- **No new problem.** `issues-lv.json` is empty and there is no comment candidate. Every difference is a known issue, a documented design, or a gap that lci reports.
- **Extracted:** 624 blocks from 145 files. 538 are workflow or action text that a loader can read; the other 86 are Helm values, issue templates, file fragments of other tools, and the like.
- **Loader:** the 538 blocks (575 files with variants, `lv-load1` to `lv-load4`) were pushed to GitHub. lci main accepts and refuses the same files as GitHub. (When one file has an early error, lci does not list later-stage errors of other files, such as a `needs:` without its job; alone, those files are refused too. Same area as #1378.) 55 blocks are refused by both: nearly all are fragments with `...`, or without `runs-on` or `steps`.
- **Where the published parser and lci disagree** (13 kinds, `lv-load5`), GitHub agrees with lci in all 13.
- **Examples run as written** (`lv-verb`, `lv-verb2`): 76 files, 108 jobs on GitHub. The job result differs in 2 jobs: #1325 (low) and the design of ADR 0116. The text of one step name differs (#938).
- **On main, one docs example crashes lci:** the `parallel:` example of the workflow syntax page has steps without `id` (known, #859). 8d724e6 runs it. The other results are the same on 8d724e6.
- **Adapted examples with printed values** (`lv-core`, `lv-reuse`, `lv-bg`, `lv-svc2`, `lv-cache`, `lv-tut`, `lv-limits`, `lv-rest`, `lv-postif`): 165 jobs on GitHub, 52 of them skipped on purpose. Only known differences, listed below.
- **Event examples** (13 blocks, 23 payloads, lci only, against the text of the page): all as the page says.
- **Silently ignored keys: none found.** Wrongly refused: only `-Infinity` as a literal in an expression (documented in ADR 0024).

"Run as written" still needed small edits: `$default-branch` and other branch names became the fixture branch, `workflow_dispatch` or `pull_request_target` became `push`, a checkout was added where the example calls a project file, Node 10 was dropped, one Node 18 became 20, and small project files were added.

## Fixtures and GitHub runs

| Fixture | Content | Jobs on GitHub | Run | Compared with |
|---|---|---|---|---|
| lv-load1 to lv-load4 | 575 workflow files, loader only | | one run per refused file | plan |
| lv-load5 | 13 files where the parser and lci disagree, one control | | https://github.com/sankalphs/lci-difftest/actions/runs/51594650282 (d02), 51594652033 (d03), 51594655938 (d04), 51594653955 (d07) refused; the others accepted | plan |
| lv-core | contexts, variables, expressions, commands, artifacts list, matrix, conditions, defaults | 40 | https://github.com/sankalphs/lci-difftest/actions/runs/51594210118, 51594210279, 51594210070, 51594210098 | default, `--isolate`, `--hosted` |
| lv-reuse | reusable workflows, composite, JavaScript and Docker action, artifact chain | 14 | https://github.com/sankalphs/lci-difftest/actions/runs/51594389108, 51594388947, 51594389099 | default, `--isolate`, `--hosted` |
| lv-bg | background steps, wait, cancel, parallel, `queue: max` | 8 | https://github.com/sankalphs/lci-difftest/actions/runs/51594396208 | 8d724e6 (main crashes, #859) |
| lv-rest | background steps with ids, step names, state, default variables, summary limit, timeout | 9 | https://github.com/sankalphs/lci-difftest/actions/runs/51597690946 | default, `--isolate`; main and 8d724e6 |
| lv-svc, lv-svc2 | service and job containers, `command`, `entrypoint`, empty image | 4 | https://github.com/sankalphs/lci-difftest/actions/runs/51594816470; 51594403562 (lv-svc, refused by both) | default, `--isolate`, `--hosted` |
| lv-cache | `cache-mode` with cache, restore and save | 7 | https://github.com/sankalphs/lci-difftest/actions/runs/51595270707 | default |
| lv-tut | Node, Python, Go, Ant and Maven tutorials | 16 | https://github.com/sankalphs/lci-difftest/actions/runs/51595199109, 51595199111, 51595199339 | default, `--isolate`, `--hosted` |
| lv-limits | 50 and 51 reusable workflows, 25 and 26 inputs, number literals, protected names | 64 (50 skipped) | https://github.com/sankalphs/lci-difftest/actions/runs/51596262093 (50, runs), 51596261498 (51, refused), 51596262111 (25, runs), 51596259462 (26, refused) | default; main, 5b2d0a9 and 8d724e6 for the loader |
| lv-postif | `post-if` with a wrong name, `secrets` in an inner `if:` | 3 | https://github.com/sankalphs/lci-difftest/actions/runs/51598950339 | default; main and 8d724e6 |
| lv-verb | 58 examples as written | 81 | https://github.com/sankalphs/lci-difftest/actions/runs/51596793966 (ADR 0116), 51596793431 (#1325) and 56 more | default, `--isolate`, `--hosted`; 8d724e6 |
| lv-verb2 | 18 examples that need project files | 27 | https://github.com/sankalphs/lci-difftest/actions/runs/51598050594 (`parallel:`) and 17 more | default (main without the `parallel:` file); 8d724e6 with all files |

## Pages

"Loaded" = checked with the loader on GitHub, in the published parser and in lci. Examples that were rewritten with `DIFF::` lines (table above) are not counted in the last two columns.

| Page | Blocks | Loaded | Refused by both | Run as written (GitHub and lci) | Run in lci with an event payload |
|---|---|---|---|---|---|
| reference/workflows-and-actions/events-that-trigger-workflows.md | 55 | 55 |  |  | 8 |
| reference/workflows-and-actions/workflow-syntax.md | 54 | 51 | 10 | 14 |  |
| reusable: actions-not-certified-by-github-comment.md | 35 | 35 |  |  |  |
| reference/workflows-and-actions/workflow-commands.md | 26 | 26 |  | 12 |  |
| how-tos/manage-runners/use-actions-runner-controller/deploy-runner-scale-sets.md | 24 | 0 |  |  |  |
| reference/workflows-and-actions/metadata-syntax.md | 21 | 19 |  | 1 |  |
| tutorials/migrate-to-github-actions/manual-migrations/migrate-from-gitlab-cicd.md | 16 | 8 | 2 | 4 |  |
| tutorials/migrate-to-github-actions/manual-migrations/migrate-from-travis-ci.md | 13 | 7 | 2 | 3 |  |
| reference/workflows-and-actions/contexts.md | 12 | 12 |  | 6 |  |
| how-tos/reuse-automations/reuse-workflows.md | 11 | 11 |  |  |  |
| tutorials/build-and-test-code/nodejs.md | 11 | 11 |  |  |  |
| reference/workflows-and-actions/expressions.md | 10 | 10 | 5 | 2 |  |
| tutorials/build-and-test-code/python.md | 10 | 10 |  |  |  |
| tutorials/migrate-to-github-actions/manual-migrations/migrate-from-azure-pipelines.md | 10 | 10 | 5 | 2 |  |
| reusable: actions-group-concurrency.md | 9 | 9 |  |  |  |
| how-tos/write-workflows/choose-what-workflows-do/find-and-customize-actions.md | 8 | 8 | 2 |  |  |
| reference/workflows-and-actions/dependency-caching.md | 8 | 3 |  | 2 |  |
| how-tos/write-workflows/choose-what-workflows-do/run-job-variations.md | 7 | 7 | 2 | 1 | 1 |
| how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow.md | 7 | 7 |  |  | 2 |
| tutorials/build-and-test-code/net.md | 7 | 7 |  |  |  |
| tutorials/migrate-to-github-actions/manual-migrations/migrate-from-circleci.md | 7 | 4 | 1 | 2 |  |
| tutorials/migrate-to-github-actions/manual-migrations/migrate-from-jenkins.md | 7 | 3 | 1 |  |  |
| how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations.md | 6 | 6 |  |  |  |
| how-tos/write-workflows/choose-what-workflows-do/use-secrets.md | 6 | 6 | 1 | 2 |  |
| tutorials/build-and-test-code/go.md | 6 | 6 |  |  |  |
| tutorials/build-and-test-code/powershell.md | 6 | 6 |  |  |  |
| tutorials/migrate-to-github-actions/automated-migrations/azure-devops-migration.md | 6 | 0 |  |  |  |
| tutorials/use-containerized-services/create-postgresql-service-containers.md | 6 | 6 |  |  |  |
| tutorials/use-containerized-services/create-redis-service-containers.md | 6 | 6 |  |  |  |
| how-tos/deploy/configure-and-manage-deployments/control-deployments.md | 5 | 5 | 3 |  |  |
| how-tos/manage-runners/larger-runners/use-larger-runners.md | 5 | 5 |  |  |  |
| tutorials/build-and-test-code/rust.md | 5 | 5 |  | 2 |  |
| tutorials/store-and-share-data.md | 5 | 5 |  | 5 |  |
| tutorials/use-actions-runner-controller/troubleshoot.md | 5 | 0 |  |  |  |
| reusable: jobs/section-using-environments-for-jobs.md | 5 | 5 |  |  |  |
| how-tos/create-and-publish-actions/manage-custom-actions.md | 4 | 4 |  |  |  |
| how-tos/manage-runners/larger-runners/use-custom-images.md | 4 | 4 | 4 |  |  |
| how-tos/write-workflows/choose-what-workflows-do/use-variables.md | 4 | 4 |  | 3 |  |
| reference/workflows-and-actions/reusing-workflow-configurations.md | 4 | 4 | 2 | 2 |  |
| tutorials/use-containerized-services/create-a-docker-container-action.md | 4 | 4 |  |  |  |
| reusable: github-token-available-permissions.md | 4 | 4 | 1 |  |  |
| how-tos/write-workflows/choose-what-workflows-do/add-scripts.md | 3 | 3 |  | 2 |  |
| how-tos/write-workflows/choose-what-workflows-do/pass-job-outputs.md | 3 | 3 | 2 | 1 |  |
| reference/security/secure-use.md | 2 | 2 |  | 1 |  |
| tutorials/migrate-to-github-actions/automated-migrations/bitbucket-pipelines-migration.md | 2 | 1 |  | 1 |  |
| reusable: jobs/section-defining-outputs-for-jobs.md | 2 | 2 |  | 2 |  |
| concepts/security/script-injections.md | 1 | 1 |  | 1 | 1 |
| concepts/workflows-and-actions/contexts.md | 1 | 1 |  | 1 |  |
| get-started/quickstart.md | 1 | 1 |  | 1 |  |
| how-tos/reuse-automations/create-workflow-templates.md | 1 | 1 |  | 1 |  |
| reference/security/securely-using-pull_request_target.md | 1 | 1 |  | 1 |  |
| reusable: matrix-variable-example.md | 1 | 1 |  | 1 |  |
| reusable: workflow-dispatch-inputs-example.md | 1 | 1 |  |  | 1 |
| 92 more pages with 1 to 3 blocks | 141 | 122 | 12 | | |

## Known differences that the examples meet

| Where | GitHub | lci | Known as |
|---|---|---|---|
| Rust page, upload with `name: <my-app>` and no matching file | green, warning | the step fails: the name is checked first (false red) | #1325 |
| Workflow syntax, `actions/checkout@v6.2.0` (no such tag) | "Unable to resolve action" | green | ADR 0116 (checked with `remote_actions`) |
| Quickstart, `${{ job.status }}` in a default step name | empty in the name | `success` in the name | #938 |
| `parallel:` and `wait-all:` with steps without `id` | green | main: panic; 8d724e6: right | #859 |
| `parallel:` end step | `Parallel group` | `Wait for parallel steps` | #872 |
| Jobs of one `concurrency` group without `--parallel` | wait, replace or cancel | run one after the other, reported as a gap | ADR 0113 |
| `concurrency.queue: max` | up to 100 jobs wait | not modelled | #985, ADR 0087 |
| `$/` action inside a composite action | runs | skipped, reported as a gap | #879 |
| `matrix` in a called job without a matrix | `null` | `{}` | #71, #95 |
| `github.artifacts`, `github.artifacts_list` | paths | empty | ADR 0119 |
| `GITHUB_RETENTION_DAYS` | 90 | empty | #773 |
| Actor, repository id and owner id variables | set | unset on this host (no GitHub login) | environment |
| `runner.environment` | `github-hosted` | `self-hosted`, right with `--hosted` | design |
| Order of the keys in `toJSON(...)` of a context | fixed order | sorted | #1466, ADR 0117 |
| Python 3.9 of the Python page | not found on ubuntu-latest, job fails | runs | #1167 |
| `pypy3.10` | PyPy | CPython | #1166 |
| setup-node `registry-url` | writes `.npmrc` | not applied, with a notice | ADR 0041 |
| Service `command:` and `entrypoint:` with a wrong context | refused | not checked | #986 |
| Composite step with only a `name:` | refused | accepted | #1048 |
| Unknown runner label | waits for a runner | runs | #373 |
| `-Infinity` in an expression | runs (https://github.com/sankalphs/lci-difftest/actions/runs/51596261850) | refused | ADR 0024 |

## Feature list

Status: *right* = accepted and the same values as GitHub in a run; *accepted* = the loader agrees with GitHub, not run; *gap* = lci says that it does not do it; *design* = documented difference.

| Group | Items | Status |
|---|---|---|
| Workflow keys | `name`, `run-name`, `on`, `env`, `defaults.run.*`, `concurrency` (`group`, `cancel-in-progress`), `permissions`, `cache-mode`, `jobs` | right (`permissions`: accepted; `run-name`: no value printed) |
| `concurrency.queue` | `single`, `max` | accepted; `max` is not modelled (#985) |
| Job keys | `name`, `needs`, `if`, `runs-on`, `env`, `outputs`, `defaults`, `strategy.*`, `continue-on-error`, `timeout-minutes`, `container.*`, `services.*` with `command` and `entrypoint`, `uses`, `with`, `secrets`, `secrets: inherit`, `cache-mode` | right (`credentials`: accepted) |
| Job keys, not run | `environment` (`name`, `url`, `deployment`), `snapshot` (`image-name`, `version`, `if`), `runs-on.group` and `labels`, `cancel-timeout-minutes` | accepted |
| Step keys | `id`, `if`, `name`, `uses`, `run`, `working-directory`, `shell`, `with`, `with.args`, `with.entrypoint`, `env`, `continue-on-error`, `timeout-minutes` | right |
| Step keys, new | `background`, `wait`, `wait-all`, `cancel`, `parallel` | right with ids; without ids #859 on main |
| Triggers | all documented events are accepted in `on:`, also with a wrong activity type, as on GitHub (#158) | accepted |
| Events that `--event` can play | push, pull_request, workflow_dispatch, workflow_run, create, delete, issue_comment, issues, label, milestone, pull_request_review, release, repository_dispatch, schedule, watch | right in the examples that were played |
| Events that it cannot play | branch_protection_rule, check_run, check_suite, deployment, deployment_status, discussion, discussion_comment, fork, gollum, image_version, merge_group, page_build, public, pull_request_review_comment, pull_request_target, registry_package, status | clear message, exit 2 |
| Filters | `branches`, `tags`, `paths` and the `-ignore` forms; 54 rows of the pattern cheat sheet | right (54 of 54 as the page says, lci only) |
| Skip markers | `[skip ci]`, `[ci skip]`, `[no ci]`, `[skip actions]`, `[actions skip]` | right (ADR 0125) |
| `workflow_call`, `workflow_dispatch` | input types, defaults, options, required, outputs, secrets; at most 25 inputs | right |
| Permissions | all documented names with `read`, `write`, `none`, and a wrong value | same as GitHub's loader |
| Contexts | every documented field of `github`, `job`, `runner`, `strategy`, `matrix`, `steps`, `needs`, `inputs`, `env`, `vars`, `secrets`, `jobs` | right, except the rows above |
| Where a context may stand | 37 keys x contexts and functions, 931 cases | 1 kind differs (#986) |
| Functions | `contains`, `startsWith`, `endsWith`, `format`, `join`, `toJSON`, `fromJSON`, `hashFiles`, `case`, `success`, `always`, `cancelled`, `failure` | right |
| Literals | decimal, octal, hex, exponent, `Infinity`, `NaN`, `+5`, `.5` | right, except `-Infinity` (ADR 0024) |
| Default variables | all of the variables page | right, except the rows above |
| Workflow commands | `debug`, `notice`, `warning`, `error`, `group`, `add-mask`, `stop-commands`, `GITHUB_ENV`, `GITHUB_OUTPUT`, `GITHUB_PATH`, `GITHUB_STATE`, `GITHUB_STEP_SUMMARY` (also over 1 MiB) | right |
| `GITHUB_ARTIFACTS`, `GITHUB_ARTIFACTS_LIST` | declare and read | right as variables; the context fields are empty (ADR 0119) |
| Lockfile `actions.lock` | read | ADR 0194, tested in other rounds, not here |
| action.yml keys | all of the metadata page, 84 cases | 4 differ from the published parser: #1048 is a real one; `secrets` in an inner `if:` and a wrong name in `post-if` fail on GitHub as in lci (`lv-postif`); `using: NODE24` fails on GitHub too (#251) |
| Limits | 50 reusable workflows, 25 dispatch inputs | right, also on 5b2d0a9 and 8d724e6 |
| Runner labels | all documented labels | known; arm, Windows and macOS are reported as substituted |

## Where GitHub differs from its own docs

Notes only; nothing to file.

- The syntax page shows `actions/checkout@v6.2.0`; the tag does not exist and the job fails.
- The Python page uses 3.9; it is not on `ubuntu-latest` (Ubuntu 26.04) and the job fails.
- The syntax page has `uses: ./.github/workflows/my-workflow` without an extension; GitHub refuses the file (https://github.com/sankalphs/lci-difftest/actions/runs/51593685484).
- The page on skipping runs gives two spellings of the trailer. Only `skip-checks: true` works, `skip-checks:true` does not (measured for ADR 0125; lci does the same).
- `needs: job1` in two blocks of the page on job outputs has no such job, so each block alone is refused.

## Not verified

- PowerShell examples: this host has no `pwsh`, a stub took its place in lci. Windows and macOS examples: lci runs them as substituted jobs, only the result was compared.
- .NET (`ci.dot.net`, `aka.ms`), and tools from `www.python.org` and `releases.astral.sh`: the network of this session refuses these hosts.
- Gradle, Ruby, Rust, Swift and Xamarin build steps, publishing, deploys, cloud logins, attestations, `gh` commands, larger runners and the runner controller: loader only.
- PostgreSQL client examples and the Redis client in a job container (containers have no internet here); the service examples used Redis and nginx.
- `environment:` in a run (it makes an environment in the repository), `snapshot:`, `schedule`, and every event other than push on GitHub.
- The default access of `cache-mode` for low-trust triggers (ADR 0173).
- 5b2d0a9 refuses `lv-verb` as a whole because of `cache-mode:` (new since then), so the examples were not run on it.

## Scripts

`lv_docs.py` extract the blocks, `lv_mkload.py` and `lv_load.py` loader fixtures and compare, `lv_feat.py` events and labels, `lv_feat2.py` 167 keys and permissions, `lv_avail.py` contexts per key, `lv_act.py` action.yml, `lv_pat.py` filters, `lv_evt.py` event examples, `lv_vcmp.py` jobs, steps and log lines of the examples as written.
