# ms: the classic mistakes "but it works on my machine"

lci main e0abca6 (and 5b2d0a9 for the issues), Linux (Ubuntu 24.04), against GitHub `ubuntu-latest`, 2026-12-24.
Question for each mistake: does lci find it before the push?

Data: `findings/ms_catalogue.json` (404 entries with id, group, text, workflow fragment, files, state of the developer's clone, result on GitHub and in the 3 modes, verdict, GitHub URL). Generator and runners: `findings/ms_gen/`.
Fixtures: `ms-cat-inv` (136 mistakes, one file each), `ms-cat-main` (196), `ms-cat-state` (36, with the state of a developer's machine), `ms-cat-ctr` (23, containers), `ms-cat-gh` (13, only on GitHub because they need sudo, apt or a write to system folders), and eleven `ms-min-*` (`ms-min-otherbranch` is an earlier form of `ms-min-warnmissing`).

## Issues (findings/issues-ms.json)

| Key | Fixture | Title |
|---|---|---|
| ms1 | `ms-min-term` | `TERM` of the user's terminal reaches the steps, also with --isolate and --hosted: `tput` passes, GitHub fails with "tput: No value for $TERM"; the same commit is green in a terminal and red from an agent (false green) |
| ms2 | `ms-min-nopersist` | A step that has no token on GitHub is green with the user's own login and leaves no gap: `gh` without `GH_TOKEN` in a job without `permissions:`, and `git push` after `persist-credentials: false`, also with --isolate and --hosted (false green) |
| ms3 | `ms-min-localimage` | (enhancement) An image that exists only on this machine (`docker build -t app:dev .`) passes in `container:`, `services:` and `docker://` without a word, also with --isolate; GitHub fails with "pull access denied" (false green) |
| ms4 | `ms-min-nocheckout` | (enhancement) Default mode: a job without `actions/checkout`, or with the checkout after the first use, sees the whole repository and is green with no warning; GitHub fails with "Did you forget to run actions/checkout" (false green) |
| ms5 | `ms-min-ignoredfile` | (enhancement) Default mode: a git-ignored file that the workflow names itself (`node-version-file: .nvmrc`, the lock file of `cache: npm`) is read from the user's work tree and passes with no warning; GitHub fails with "does not exist" (false green) |
| ms6 | `ms-min-filemode` | (enhancement) (Linux) `core.fileMode=false`: a script that git stores as 100644 passes in the default mode without the exec bit warning that Windows and WSL drives get; GitHub fails with "Permission denied" (false green) |
| ms7 | `ms-min-warnmissing` | Default mode: the "reads git history" warning does not know the base branch or tags: `git diff origin/main...HEAD`, `git show origin/main:file`, `git checkout main`, `git tag --list` after a shallow checkout pass unnoticed; GitHub fails (false green) |
| ms8 | `ms-min-warnfalse` | (low) False warnings "reads git history" and "no step sets git user.name": `HEAD^{tree}`, `git describe --always`, `git commit` in a comment or a string, `git config --replace-all user.name`, and an identity set by a local action |

Comment candidate: `findings/ms_c976.md` (a tag that was never pushed; the default depth with `fetch-tags: true` too).

## Counts per group

| Group | Entries | caught | same | said | design | known | new | environment | GitHub only |
|---|---|---|---|---|---|---|---|---|---|
| syntax | 76 | 59 | 14 |  | 1 |  | 2 |  |  |
| expressions | 63 | 35 | 27 |  | 1 |  |  |  |  |
| reusable | 24 | 19 | 4 |  |  | 1 |  |  |  |
| triggers | 21 | 5 | 13 |  | 2 | 1 |  |  |  |
| shell | 47 | 30 | 16 |  |  |  |  | 1 |  |
| jobs | 19 | 6 | 10 |  | 2 | 1 |  |  |  |
| artifacts and caches | 22 | 14 | 4 | 2 | 2 |  |  |  |  |
| permissions and tokens | 12 | 6 | 3 | 1 |  |  | 1 | 1 |  |
| environment | 18 | 9 | 3 |  | 1 | 2 | 2 | 1 |  |
| git | 16 | 12 | 1 | 2 | 1 |  |  |  |  |
| reusable and composite | 14 | 7 | 7 |  |  |  |  |  |  |
| my machine | 36 |  |  | 1 | 12 | 12 | 11 |  |  |
| services and containers | 23 | 17 | 3 |  |  | 3 |  |  |  |
| changes the machine | 13 |  |  |  |  |  |  |  | 13 |
| **all** | 404 | 219 | 105 | 6 | 22 | 20 | 16 | 3 | 13 |

- caught: GitHub fails or refuses the file, and lci does the same in the default mode.
- same: GitHub is green too, or starts nothing, and lci gives the same result. Nobody finds the mistake.
- said: lci is green, but a gap or a warning names the reason.
- design: an ADR or the README gives the difference (most: shared work tree, caught with `--isolate`).
- known: an open or closed issue has it. new: an issue of this list. environment: caused by this test machine, not judged.

## Mistakes that GitHub reports (275 entries that ran in lci), per mode

| Mode | Red or refused in lci too | Green in lci |
|---|---|---|
| default | 220 | 55 |
| isolate | 246 | 29 |
| hosted | 248 | 27 |

`lci push` isolates by default, so the row `isolate` is the one for the push guard. What stays green there is mostly the machine of the developer: home folder, exported variables, logins, tools, local images, local tags, and files that are not committed yet.

`--hosted` finds only two more than `--isolate`: an unavailable Python version (syp04) and a `container:` image that exists only here (st29).

## False alarms (GitHub green, lci red)

- rel12, `type: bool` of a dispatch input: known #1156.
- env07, a hard `/home/runner/work/...` path: design (ADR 0083), lci has the paths of this machine.
- rel07, rel08: lci runs a workflow whose `paths:` do not match, only for a new branch from a root commit: design (ADR 0077).
- Six false warnings on green jobs: ms8.

## 5b2d0a9

The catalogue was also run with 5b2d0a9 in the default mode (all but `syntax.yml` of ms-cat-main, which 5b2d0a9 refuses because of `shell: bsh`). No entry is right in 5b2d0a9 and wrong in main. Main now agrees with GitHub in about 14 entries where 5b2d0a9 did not (for example syn05, syn13, syn28, syn53, reu13, reu15, reu16, rcp12, job20, rel01, rel02, rel13, rel14, rel18, exq11, per04, rcp16).

## Not verified

- Nothing about Windows, WSL or macOS.
- `ms-cat-gh` was not run in lci.
- git13 and st11 use a small text in place of an LFS pointer (GitHub refuses a push with an unknown LFS object), so real LFS files are not tested.
- per01 (`git push` with `contents: read`): the proxy of this machine gives git a login, so lci passes here; not an lci result. ms2 uses a dummy credential helper and `git credential fill` in its place.
- Env06 and ctr12 differ because lci ran as root here (#1299).
- Warning annotations of green jobs on GitHub were not compared.

## Table

| Id | Mistake | GitHub | default | --isolate | --hosted | Verdict |
|---|---|---|---|---|---|---|
| | **syntax** | | | | | |
| syn01 | A tab in the indentation | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505917481) | refused | refused | refused | caught |
| syn02 | Unquoted `!` starts a YAML tag: `if: !cancelled()` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505797472) | refused | refused | refused | caught |
| syn03 | `: ` in a plain `run:` value | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505919269) | refused | refused | refused | caught |
| syn04 | `: ` in a step name | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505788161) | refused | refused | refused | caught |
| syn05 | Typo in a trigger key: `branch:` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955187) | success | success | success | same, green |
| syn06 | Typo `runs_on:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505876722) | refused | refused | refused | caught |
| syn07 | `runs-on` missing | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505828874) | refused | refused | refused | caught |
| syn08 | `step:` in place of `steps:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505807341) | refused | refused | refused | caught |
| syn09 | A step with `uses` and `run` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505914548) | refused | refused | refused | caught |
| syn10 | `env:` written as a list | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505808737) | refused | refused | refused | caught |
| syn11 | `env:` two times in one job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505932222) | refused | refused | refused | caught |
| syn12 | Two steps with the same id | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505813190) | refused | refused | refused | caught |
| syn13 | `uses: actions/checkout` without a version | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505814872) | refused | refused | refused | caught |
| syn14 | `timeout-minutes: 10m` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505889329) | refused | refused | refused | caught |
| syn15 | `needs` names a job that does not exist | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505844016) | refused | refused | refused | caught |
| syn16 | `needs: build, test` as one string | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505849629) | refused | refused | refused | caught |
| syn17 | A circle of `needs` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505832189) | refused | refused | refused | caught |
| syn18 | A cron line with 4 fields | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505817759) | refused | refused | refused | caught |
| syn19 | All of the file is a comment | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505819059) | refused | refused | refused | caught |
| syn20 | Merge key `<<: *base` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505851405) | refused | refused | refused | caught |
| syn21 | Merge key in a job, anchor on another job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505894145) | refused | refused | refused | caught |
| syn22 | A job id that starts with a digit | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505925125) | refused | refused | refused | caught |
| syn23 | A job id with a blank | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505904081) | refused | refused | refused | caught |
| syn24 | A list as an action input: `path: [a, b]` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505820726) | refused | refused | refused | caught |
| syn25 | `shell: bash` on the job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505937730) | refused | refused | refused | caught |
| syn26 | `defaults: shell:` without `run:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505881505) | refused | refused | refused | caught |
| syn27 | `working-directory` on a `uses` step | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505949719) | refused | refused | refused | caught |
| syn28 | `concurrency` without a group | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505907498) | refused | refused | refused | caught |
| syn29 | `permissions: content: read` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505799025) | refused | refused | refused | caught |
| syn30 | `permissions: contents: readonly` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505791322) | refused | refused | refused | caught |
| syn31 | An event name with a typo: `on: pushes` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505895623) | refused | refused | refused | caught |
| syn32 | `on: [push, pull-request]` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505847986) | refused | refused | refused | caught |
| syn33 | `branches` with `branches-ignore` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505824070) | refused | refused | refused | caught |
| syn34 | The value of `run` is a list | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505858221) | refused | refused | refused | caught |
| syn35 | `steps` is a mapping, no list | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505859685) | refused | refused | refused | caught |
| syn36 | `matrix` as a list of values | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505856580) | refused | refused | refused | caught |
| syn37 | `strategy` keys without `matrix:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505871625) | refused | refused | refused | caught |
| syn38 | `include` as a mapping | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505934068) | refused | refused | refused | caught |
| syn39 | An open quote | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505885014) | refused | refused | refused | caught |
| syn40 | `%` or `@` at the start of a plain value | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505825737) | refused | refused | refused | caught |
| syn41 | `run: \|` with a line that is indented less | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505897517) | refused | refused | refused | caught |
| syn42 | `run: \|` with a heredoc at column 0 | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505911158) | refused | refused | refused | caught |
| syn43 | `on:` missing | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505886512) | refused | refused | refused | caught |
| syn44 | `secrets:` on a step | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505842149) | refused | refused | refused | caught |
| syn45 | `needs` on a step | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505899038) | refused | refused | refused | caught |
| syn46 | `continue-on-error: yes please` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505840678) | refused | refused | refused | caught |
| syn47 | A docker action with a blank after `docker://`... wrong `uses: ./` with ref | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505955230) | failure | failure | failure | caught |
| syn48 | File name with `.YML` in capitals | no run | no run | no run | no run | caught; lci: no workflow files |
| syn49 | `env` values that are a mapping | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505939474) | refused | refused | refused | caught |
| syn50 | `on: push:` and `on: pull_request:` as two `on:` keys | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505936049) | refused | refused | refused | caught |
| syn51 | `jobs.<id>.name` is a list, no string | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505802662) | refused | refused | refused | caught |
| syn52 | `environment:` with a wrong key | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505827478) | refused | refused | refused | caught |
| syn53 | `types` on push | no run | no run | no run | no run | same, not started |
| syn54 | Editor left a merge conflict marker | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505912866) | refused | refused | refused | caught |
| syn55 | Smart quotes from a web page around an `if` value | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505951537) | refused | refused | refused | caught |
| syn56 | A `-` too much: the job is a list | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505927000) | refused | refused | refused | caught |
| | **expressions** | | | | | |
| exp01 | Typo in a context name: `gihub.ref` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505875119) | refused | refused | refused | caught |
| exp02 | `secrets` in the `if:` of a step | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505928760) | refused | refused | refused | caught |
| exp03 | `secrets` in the `if:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505784863) | refused | refused | refused | caught |
| exp04 | `env` in the `if:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505786421) | refused | refused | refused | caught |
| exp05 | `matrix` in the `if:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505830431) | refused | refused | refused | caught |
| exp06 | `env` in `runs-on` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505864940) | refused | refused | refused | caught |
| exp07 | `env` in the `env:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505942798) | refused | refused | refused | caught |
| exp08 | A workflow `env:` that reads another key of it | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505810235) | refused | refused | refused | caught |
| exp09 | One `=` in a comparison | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505878449) | refused | refused | refused | caught |
| exp10 | Double quotes in an expression | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505900834) | refused | refused | refused | caught |
| exp11 | `${{ }}` in a shell comment | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505866528) | refused | refused | refused | caught |
| exp12 | An empty `${{ }}` in a shell comment | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505880071) | refused | refused | refused | caught |
| exp13 | `${{ github.sha }` with one brace | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505811650) | refused | refused | refused | caught |
| exp14 | A function that does not exist: `trim()` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505887890) | refused | refused | refused | caught |
| exp15 | JavaScript in an expression: `github.ref.replace(...)` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505921277) | refused | refused | refused | caught |
| exp16 | Shell variable in `if:`: `$GITHUB_REF == ...` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505868181) | refused | refused | refused | caught |
| exp17 | Nested `${{ ${{ }} }}` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505870049) | refused | refused | refused | caught |
| exp18 | `a ? b : c` in an expression | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505902631) | refused | refused | refused | caught |
| exp19 | `github.event.inputs` with a dash and minus: `inputs.a - 1` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505890898) | refused | refused | refused | caught |
| exp20 | `steps` context in the `env:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505789692) | refused | refused | refused | caught |
| exp21 | `runner` context in the `env:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505923244) | refused | refused | refused | caught |
| exp22 | `needs` in a workflow `env:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505892791) | refused | refused | refused | caught |
| exp23 | `hashFiles` in the `env:` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505834570) | refused | refused | refused | caught |
| exp24 | `always` without brackets | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505948185) | refused | refused | refused | caught |
| exp25 | `success()` in a `run:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505853203) | refused | refused | refused | caught |
| exp26 | `failure()` with a `!` and no quotes: `if: ! failure()` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955310) | success | success | success | same, green |
| exp27 | `secrets` in `runs-on` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505905679) | refused | refused | refused | caught |
| exp28 | `secrets` in a matrix | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505839036) | refused | refused | refused | caught |
| exp29 | `env` in the `strategy` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505794478) | refused | refused | refused | caught |
| exp30 | `env` in the `name` of a job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505854900) | refused | refused | refused | caught |
| exp31 | `env` in `uses:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505908962) | refused | refused | refused | caught |
| exp32 | `env` in the `concurrency` group | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505883237) | refused | refused | refused | caught |
| exp33 | `env` in the `container` image | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505800879) | refused | refused | refused | caught |
| exp34 | `and` / `or` in place of `&&` / `\|\|` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505873561) | refused | refused | refused | caught |
| exp35 | A `-` in a name without the index form: `github.event.head-commit` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955192) | success | success | success | same, green |
| | **reusable** | | | | | |
| reu01 | A call job that also has `steps` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505837524) | refused | refused | refused | caught |
| reu02 | A call job with `timeout-minutes` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505822322) | refused | refused | refused | caught |
| reu03 | A call job with `env` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505792925) | refused | refused | refused | caught |
| reu04 | A required input is missing | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505955239) | refused | refused | refused | caught |
| reu05 | An input that the called file does not have | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505955292) | refused | refused | refused | caught |
| reu06 | A text for a number input | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505955346) | refused | refused | refused | caught |
| reu07 | The text 'true' for a boolean input | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505955309) | success | success | success | known #1043; text for a boolean call input |
| reu08 | A required secret is not passed | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505955223) | refused | refused | refused | caught |
| reu09 | The called file has no `workflow_call` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505954821) | refused | refused | refused | caught |
| reu10 | The called file is in a subfolder | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505795985) | refused | refused | refused | caught |
| reu11 | The called file does not exist | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505954932) | refused | refused | refused | caught |
| reu12 | `env` in the `with:` of a call | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505804085) | refused | refused | refused | caught |
| reu13 | The called job asks for more permissions than the caller has | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505955329) | refused | refused | refused | caught |
| reu14 | `secrets: inherit` with a typo: `inherits` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505941137) | refused | refused | refused | caught |
| reu15 | A called file without the `.github/workflows` folder | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505805758) | refused | refused | refused | caught |
| reu16 | A local call with a ref: `./.github/workflows/_ok.yml@main` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505930518) | refused | refused | refused | caught |
| reu17 | `with:` on a normal job | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505916076) | refused | refused | refused | caught |
| reu18 | A called file with an input without `type` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505954830) | refused | refused | refused | caught |
| reu19 | `secrets` in the `with:` of a call | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505861424) | refused | refused | refused | caught |
| rcp12 | `uses: .github/actions/ok` without `./` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505863375) | refused | refused | refused | caught |
| rcp09 | Output of a called workflow not declared in `workflow_call.outputs` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955115) | success | success | success | same, green |
| rcp17 | Called workflow output that names a job that is not there | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955352) | success | success | success | same, green |
| job20 | `max-parallel: 0` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955213) | success | success | success | same, green |
| syp21 | `timeout-minutes: 0.05` on a step | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955190) | success | success | success | same, green |
| | **triggers** | | | | | |
| rel01 | `release: types: [publish]` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955291) | success | success | success | same, green |
| rel02 | `pull_request: types: [merged]` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955217) | success | success | success | same, green |
| rel03 | Only `on: push: tags`: a branch push starts nothing | no run | no run | no run | no run | same, not started |
| rel04 | `branches: [fx]` for a branch with a slash | no run | no run | no run | no run | same, not started |
| rel05 | `branches: [fx*]`: one star does not cross a slash | no run | no run | no run | no run | same, not started |
| rel06 | `branches: [refs/heads/fx/**]` | no run | no run | no run | no run | same, not started |
| rel07 | `paths: [src]` without `/**` | no run | success | success | success | design (ADR 0077); new branch from a root commit: lci runs a workflow whose paths are unknown |
| rel08 | `paths: ['./src/**']` | no run | success | success | success | design (ADR 0077); as rel07 |
| rel09 | `paths: ['src/**']` right form | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955325) | success | success | success | same, green |
| rel10 | A regular expression in a tag filter: `v[0-9]+.[0-9]+`, and `branches` with a regex | no run | no run | no run | no run | same, not started |
| rel11 | `workflow_run` without `workflows` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505816197) | refused | refused | refused | caught |
| rel12 | `workflow_dispatch` input type `bool` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955158) | refused | refused | refused | known #1156; false alarm: `type: bool` of a dispatch input is refused |
| rel13 | `workflow_dispatch` choice without options | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955150) | success | success | success | same, green |
| rel14 | More than 25 inputs... default that is no option | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955266) | success | success | success | same, green |
| rel15 | `schedule` as a mapping: `schedule: cron:` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505944771) | refused | refused | refused | caught |
| rel16 | `push: branches: main` with a trailing comma list `main, dev` | no run | no run | no run | no run | same, not started |
| rel17 | `tags` and `paths` with a branch push | no run | no run | no run | no run | same, not started |
| rel18 | A cron time zone field: `timezone: Mars/Base` | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505946361) | refused | refused | refused | caught |
| rel19 | `cron` with a sixth field for seconds | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505836100) | refused | refused | refused | caught |
| rel20 | `cron: 0 25 * * *`: an hour that does not exist | [refused](https://github.com/sankalphs/lci-difftest/actions/runs/51505846298) | refused | refused | refused | caught |
| rel21 | `cron` more often than each 5 minutes | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505955257) | success | success | success | same, green |
| | **syntax** | | | | | |
| syp01 | `if: ${{ false }} && true`: text after the braces makes a string that is always true | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682979) | success | success | success | same, green |
| syp02 | `if: \|` with `${{ false }}` and a newline: always true | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682789) | success | success | success | same, green |
| syp03 | `if: ${{ github.ref == 'x' }} \|\| ${{ false }}`: two braces, always true | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175683012) | success | success | success | same, green |
| syp04 | `python-version: 3.10` without quotes becomes 3.1 | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682992) | success | success | failure | design (ADR 0041); gap `version:`; --hosted fails |
| syp05 | Matrix `[3.9, 3.10]` without quotes | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682132) | success | success | success | same, green |
| syp06 | `MODE: 0755` and `010` in env | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682807) | success | success | success | same, green |
| syp07 | `FLAG: yes/on/True/null/~` in env | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682775) | success | success | success | same, green |
| syp08 | `VERSION: 1.10` / `1.0` in env | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682739) | success | success | success | same, green |
| syp09 | A long digit string (`COMMIT: 1234567e5`, account id with a leading 0) without quotes | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682778) | success | success | success | same, green |
| syp10 | ` #` in a plain `run:` value cuts the command | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682700) | success | success | success | same, green |
| syp11 | `run: >` joins the lines to one command | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682938) | failure | failure | failure | caught |
| syp12 | `run: >` with an `if` block | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682962) | failure | failure | failure | caught |
| syp13 | `run: \|` with a trailing `\` and a blank behind it | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682960) | failure | failure | failure | caught |
| syp14 | Env name with a dash is not readable in the shell | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682633) | success | success | success | same, green |
| syp15 | `uses: ./.github/actions/ok` without checkout | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682587) | success | failure | failure | new ms4; design (ADR 0030): shared work tree; caught with --isolate |
| syp16 | No checkout step: `cat app.txt` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682953) | success | failure | failure | new ms4; design (ADR 0030): shared work tree; caught with --isolate |
| syp17 | `working-directory` of a folder that is not there | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175683082) | failure | failure | failure | caught |
| syp18 | Env map in a step reads its own keys | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175683051) | success | success | success | same, green |
| syp19 | `if: 'false'` / `if: "0"` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682987) | success | success | success | same, green |
| syp20 | A step key `shell` with a typo value: `shell: bsh` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983470/job/159175682983) | failure | failure | failure | caught |
| | **expressions** | | | | | |
| exq01 | Typo in a property: `github.evnt_name` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175681765) | success | success | success | same, green |
| exq02 | Typo in a step id: `steps.biuld` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682411) | success | success | success | same, green |
| exq03 | Job output not declared in `outputs:` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682329) | success | success | success | same, green |
| exq04 | `needs.a` read by a job that needs only `b` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682482) | success | success | success | same, green |
| exq05 | A step of another job: `steps.s` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682401) | success | success | success | same, green |
| exq06 | Boolean input compared with 'true' | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175683031) | success | success | success | same, green |
| exq07 | Output 'false' as a condition: a text is true | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682605) | success | success | success | same, green |
| exq08 | `github.ref == 'main'` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682298) | success | success | success | same, green |
| exq09 | `cond && '' \|\| 'default'`: empty middle value | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682691) | success | success | success | same, green |
| exq10 | `fromJSON` of an empty output | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682237) | failure | failure | failure | caught |
| exq11 | `fromJSON` of text with single quotes | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682763) | success | success | success | same, green |
| exq12 | `hashFiles` of a name that is not there | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682712) | success | success | success | same, green |
| exq13 | `hashFiles` before checkout | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682648) | success | success | success | design (ADR 0030): shared work tree; caught with --isolate; both green, other value |
| exq14 | `env.HOME`, `env.PATH`: only variables of `env:` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682770) | success | success | success | same, green |
| exq15 | `vars.X` that is not set | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682621) | success | success | success | same, green |
| exq16 | `outcome` against `conclusion` with continue-on-error | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682344) | success | success | success | same, green |
| exq17 | `steps.s.outcome == 'failed'` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682326) | success | success | success | same, green |
| exq18 | Pull request number on push | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682276) | success | success | success | same, green |
| exq19 | A value with a quote put into the script | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682303) | failure | failure | failure | caught |
| exq20 | A value with a backtick and `$` put into the script | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682823) | success | success | success | same, green |
| exq21 | `inputs.x` on a push event | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682460) | success | success | success | same, green |
| exq22 | `contains` with a text in place of a list | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682440) | success | success | success | same, green |
| exq23 | A job output that is `steps.x` without braces | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682284) | success | success | success | same, green |
| exq24 | `cache-hit != true`: text against Boolean | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682149) | success | success | success | same, green |
| exq25 | `toJSON(...)` in double quotes of the shell | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682191) | success | success | success | same, green |
| exq26 | `github.event_name == 'push' && github.event.inputs.env` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682268) | success | success | success | same, green |
| exq27 | `matrix.x` in a job without a matrix | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682372) | success | success | success | same, green |
| exq28 | Order of versions: `'3.10' > '3.9'` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983402/job/159175682240) | success | success | success | same, green |
| | **shell** | | | | | |
| shl01 | No pipefail without `shell: bash` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683005) | success | success | success | same, green |
| shl02 | `shell: bash` has pipefail: `yes \| head -1` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683021) | failure | failure | failure | caught |
| shl03 | `set -e` is off in a function that an `if` calls | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682973) | success | success | success | same, green |
| shl04 | `export X=$(false)` hides the failure | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683041) | success | success | success | same, green |
| shl05 | `X=$(grep ...)` with no match ends the step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682926) | failure | failure | failure | caught |
| shl06 | `((i++))` from 0 ends the step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682403) | failure | failure | failure | caught |
| shl07 | `$?` after a command that fails | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683072) | failure | failure | failure | caught |
| shl08 | `cd` in one step, the next step is back in the root | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682967) | failure | failure | failure | caught |
| shl09 | `export` in one step, read in the next | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683296) | failure | failure | failure | caught |
| shl10 | `$GITHUB_ENV` read in the same step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683156) | failure | failure | failure | caught |
| shl11 | More lines in one output without a heredoc | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682988) | failure | failure | failure | caught |
| shl12 | Heredoc end mark in `$GITHUB_OUTPUT` is missing | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683371) | failure | failure | failure | caught |
| shl13 | A file without a newline at its end before the end mark | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683284) | failure | failure | failure | caught |
| shl14 | Blanks round `=`: `echo "v = 1" >> $GITHUB_OUTPUT` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683248) | success | success | success | same, green |
| shl15 | `echo v=1 > $GITHUB_OUTPUT` two times: only the last stays | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175684070) | success | success | success | same, green |
| shl16 | `::set-output` (deprecated) | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683130) | success | success | success | same, green |
| shl17 | `::set-env` (disabled) | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682965) | failure | failure | failure | caught |
| shl18 | CRLF in a committed script | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683100) | failure | failure | failure | caught |
| shl19 | CRLF in a script that `bash` runs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683172) | success | success | success | same, green |
| shl20 | `**` without globstar | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683634) | success | success | success | same, green |
| shl21 | A glob without a match goes on as text | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682970) | success | success | success | same, green |
| shl22 | `shell: sh` with `[[` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683141) | success | success | success | same, green |
| shl23 | `shell: sh` with an array | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683107) | failure | failure | failure | caught |
| shl24 | `shell: sh` with `source` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683163) | failure | failure | failure | caught |
| shl25 | `sh script.sh` with bash code | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683146) | failure | failure | failure | caught |
| shl26 | `#!/bin/sh` with bash code, works where sh is bash | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683096) | failure | failure | failure | caught |
| shl27 | `echo -e` with `shell: sh` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683164) | success | success | success | same, green |
| shl28 | `[ $X = y ]` with an empty X | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683071) | failure | failure | failure | caught |
| shl29 | `read` waits for a person | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683218) | failure | failure | failure | caught |
| shl30 | `sed -i ''` from macOS | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175682943) | failure | failure | failure | caught |
| shl31 | `date -v`, `stat -f` from macOS | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683272) | failure | failure | failure | caught |
| shl32 | `~` in quotes | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683068) | failure | failure | failure | caught |
| shl33 | A server in the background, test starts at once | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683179) | failure | failure | failure | caught |
| shl34 | A function or alias of `~/.bashrc` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683331) | failure | failure | failure | caught |
| shl35 | `exit 0` in a sourced file ends the step early | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683245) | success | success | success | same, green |
| shl36 | `cmd1; cmd2` in one line: with -e | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683131) | failure | failure | failure | caught |
| shl37 | `set +e` forgotten: the last command counts | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683269) | success | success | success | same, green |
| shl38 | `make` with blanks in place of a tab | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683342) | failure | failure | failure | caught |
| shl39 | `xargs` with an empty input runs once | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683238) | failure | failure | failure | caught |
| shl40 | Arithmetic with a leading zero: `$((08 + 1))` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683171) | failure | failure | failure | caught |
| shl41 | `grep -c` with zero matches ends the step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683305) | failure | failure | failure | caught |
| shl42 | `diff` / `cmp` that finds a difference in `shell: python` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683211) | success | success | success | same, green |
| shl43 | Subshell keeps the variable: `cat f \| while read` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683364) | success | success | success | same, green |
| shl44 | More lines in `$GITHUB_PATH` with `$HOME` in single quotes | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683660) | failure | failure | failure | caught |
| shl45 | `export PATH=` in a step does not stay | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683256) | failure | failure | failure | caught |
| shl46 | `GITHUB_ENV` with `NODE_OPTIONS` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683300) | success | success | success | environment; NODE_OPTIONS of this container; the class is #1098 |
| shl47 | `GITHUB_ENV` with a `GITHUB_*` or `CI` name | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983475/job/159175683297) | success | success | success | same, green |
| | **jobs** | | | | | |
| job01 | A tracked file changed by another job | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682463) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| job02 | A job after a skipped job is skipped too | [skipped](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175683928) | skipped | skipped | skipped | same, not started |
| job03 | `if: always()` runs a deploy after failed tests | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682251) | failure | failure | failure | caught |
| job04 | `if:` without a status function after a failed need | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682483) | failure | failure | failure | caught |
| job05 | A gate job that does not look at `skipped` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682500) | failure | failure | failure | caught |
| job06 | `continue-on-error` on a job: the needs result | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682944) | failure | failure | failure | caught |
| job07 | Matrix `include` that makes a new leg | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682496) | success | success | success | same, green |
| job08 | Matrix `include` alone adds a key to all legs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682414) | success | success | success | same, green |
| job09 | Matrix `exclude` with a value of another type | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682676) | success | success | success | same, green |
| job10 | Outputs of a matrix job: one value for all legs | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682509) | success | success | success | same, green |
| job11 | `GITHUB_ENV` does not go to the next job | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682506) | success | success | success | same, green |
| job12 | Dynamic matrix from an empty output | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682824) | success | success | success | same, green |
| job13 | Dynamic matrix that is an empty list | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682977) | success | success | success | same, green |
| job14 | A virtual environment of another job | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682677) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| job15 | A file in `/tmp` or `$HOME` of another job | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682949) | success | success | success | known #1192; home folder of the user, ADR 0087 |
| job16 | A skipped step gives an empty output | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682918) | failure | failure | failure | caught |
| job17 | A step after a failed step without `if: always()` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682689) | failure | failure | failure | caught |
| job18 | `cancelled()` misspelled as `canceled()` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682686) | success | success | success | same, green |
| job19 | Two jobs with the same `name:` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983403/job/159175682978) | success | success | success | same, green |
| | **artifacts and caches** | | | | | |
| art01 | A wrong upload path: only a warning, the download fails | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682479) | failure | failure | failure | caught |
| art02 | Hidden files are left out | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682630) | failure | failure | failure | caught; both fail; default mode lists other files (shared work tree) |
| art03 | One artifact name used two times in a job | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682544) | failure | failure | failure | caught |
| art04 | `upload-artifact@v3` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682050) | success | success | success | said (gap); deprecated action: gap `unsupported:invalid-step` |
| art05 | `actions/cache@v2` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682391) | success | success | success | said (gap); as art04 |
| art06 | Branch name with a slash in the artifact name | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682405) | failure | failure | failure | caught |
| art07 | Exec bit is lost in an artifact | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682698) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| art08 | Artifact root: `path: dist/` puts the files in the root | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682972) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| art09 | Download without a name: one folder per artifact | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159176369900) | failure | failure | failure | caught |
| art10 | Empty folders and links in an artifact | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682540) | failure | failure | failure | caught |
| art11 | Artifact of a job that is not in `needs` (never made) | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175683183) | failure | failure | failure | caught |
| art12 | Cache path differs between save and restore | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175683108) | success | success | success | same, green |
| art13 | A comma in the cache key | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175683075) | failure | failure | failure | caught |
| art14 | A cache key over 512 characters | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682760) | failure | failure | failure | caught |
| art15 | `restore-keys` as a comma list | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682768) | failure | failure | failure | caught |
| art16 | `cache: npm` without a lock file | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682645) | failure | failure | failure | caught |
| art17 | `cache: pip` without a requirements file | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175683066) | failure | failure | failure | caught |
| art18 | `retention-days: 400` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175683203) | success | success | success | same, green |
| art19 | `if-no-files-found: fail` (a value that does not exist) | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682929) | failure | failure | failure | caught |
| art20 | A cache key with a hash of nothing: the same key for ever | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682786) | success | success | success | same, green |
| art21 | Upload of `~/out` and `$HOME/out` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682931) | failure | failure | failure | caught |
| art22 | Cache saved in a step that a failed job never reaches; `cache-hit` in a next step | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983391/job/159175682751) | success | success | success | same, green |
| | **permissions and tokens** | | | | | |
| per01 | `git push` with `contents: read` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682044) | success | success | success | environment; the proxy of this machine gives git a login; not judged |
| per02 | `gh` without `GH_TOKEN` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682504) | failure | failure | failure | caught |
| per03 | A secret that is not defined: empty | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682741) | success | success | success | same, green |
| per04 | checkout with `token: ${{ secrets.PAT }}` that is not defined | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682529) | failure | failure | failure | caught |
| per05 | `$GITHUB_TOKEN` is not in the environment of a `run` step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682635) | failure | failure | failure | caught |
| per06 | A job output with a masked value is dropped | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682602) | failure | failure | failure | caught |
| per07 | No `id-token: write`: no OIDC address | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682399) | failure | failure | failure | caught |
| per08 | checkout of another repository that the token cannot read | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682632) | success | success | success | said (gap); gap checkout-other-repo |
| per09 | `persist-credentials: false`, then `git push` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682555) | success | success | success | new ms2; shown with a dummy credential helper |
| per10 | A secret is empty in a called workflow without `secrets:` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682997) | failure | failure | failure | caught |
| per12 | A masked short value hides other text | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682971) | success | success | success | same, green |
| per13 | `permissions: {}` and checkout of a public repository | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983426/job/159175682351) | success | success | success | same, green |
| | **environment** | | | | | |
| env01 | Time zone is UTC | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682017) | success | success | success | same, green |
| env02 | Locale of the runner | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682267) | success | success | success | known #1141; both green, LANG |
| env03 | No terminal: `tput cols` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682070) | success | success | success | new ms1; TERM |
| env04 | `docker run -it` without a terminal | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175681690) | failure | failure | failure | caught |
| env05 | No editor: `git commit` without `-m` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175681979) | failure | failure | failure | caught |
| env06 | `sudo` in a script | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682111) | success | success | success | known #1299; lci ran as root |
| env07 | Hard path of the runner: `/home/runner/work/...` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682646) | failure | failure | failure | design (ADR 0083); false alarm: the paths of this machine are not `/home/runner/work` |
| env08 | `python` 2 names and `pip install` outside a venv | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682995) | success | success | success | same, green |
| env09 | `docker-compose` with a dash | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682574) | failure | failure | failure | caught |
| env10 | A tool that no runner image has | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682954) | failure | failure | failure | caught |
| env11 | No display: a GUI test | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682533) | failure | failure | failure | caught |
| env12 | `CI=true` turns warnings into errors | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682534) | success | success | success | same, green |
| env13 | Colour codes when a tool looks at `TERM` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682151) | success | success | success | new ms1; both green, other value |
| env14 | `$USER` / `$SHELL` / `$LOGNAME` in a script | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682734) | success | success | success | environment; LOGNAME is not set in this container |
| env15 | `npm ci` without a lock file | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682795) | failure | failure | failure | caught |
| env16 | `npm ci` with a lock file that does not match | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682592) | failure | failure | failure | caught |
| env17 | Import with a wrong letter case | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682835) | failure | failure | failure | caught |
| env18 | `import` of a package that is in no manifest | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983345/job/159175682951) | failure | failure | failure | caught |
| | **git** | | | | | |
| git01 | `git describe --tags` without tags | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682845) | failure | failure | failure | caught |
| git03 | `git checkout main` in a checkout of one branch | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682415) | failure | failure | failure | caught |
| git04 | `git diff origin/main` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682542) | failure | failure | failure | caught |
| git05 | `git diff HEAD~1` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682485) | failure | failure | failure | caught |
| git06 | Name of the current branch | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682757) | success | success | success | same, green |
| git07 | A script without the exec bit | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682202) | failure | failure | failure | caught |
| git08 | An empty folder is not in git | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682613) | failure | failure | failure | caught |
| git09 | Branch name with a slash as a file name | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682783) | failure | failure | failure | caught |
| git10 | A link to a file outside the repository | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682441) | failure | failure | failure | caught |
| git11 | Generated file is not up to date: `git diff --exit-code` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682606) | failure | failure | failure | caught |
| git12 | `git status --porcelain` finds the build output | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682990) | failure | failure | failure | caught |
| git13 | LFS file without `lfs: true` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682627) | failure | failure | failure | caught |
| git14 | `git submodule update` with an address that needs a key | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682947) | failure | failure | failure | caught |
| git15 | Two checkouts into one folder: the second removes the first | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682511) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| git16 | checkout with `path: sub`, then commands in the root | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682502) | success | failure | failure | said (gap); gap checkout-path; caught with --isolate |
| git02 | `git commit` without a name and e-mail | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983515/job/159175682624) | success | success | success | said (warning); identity warning in all modes |
| | **reusable and composite** | | | | | |
| rcp01 | Composite step without `shell:` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683377) | failure | failure | failure | caught |
| rcp02 | `secrets` in a composite action | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683374) | failure | failure | failure | caught |
| rcp03 | Composite input 'false' as a condition | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683434) | success | success | success | same, green |
| rcp04 | Workflow `env:` is not passed to a called workflow | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683419) | success | success | success | same, green |
| rcp05 | A reusable workflow as a step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683463) | failure | failure | failure | caught |
| rcp06 | A required composite input is missing: no error | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175682956) | success | success | success | same, green |
| rcp07 | Composite script path relative to the action folder | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683220) | failure | failure | failure | caught |
| rcp08 | Composite output without a mapping | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683266) | success | success | success | same, green |
| rcp10 | Input as `$INPUT_NAME` in a composite action | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683568) | success | success | success | same, green |
| rcp11 | Folder of a local action without `action.yml` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683411) | failure | failure | failure | caught |
| rcp13 | Composite `working-directory` is not taken from `defaults` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683323) | success | success | success | same, green |
| rcp14 | `timeout-minutes` in a composite step | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683544) | failure | failure | failure | caught |
| rcp15 | A node action whose `dist/` is not committed | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683410) | failure | failure | failure | caught |
| rcp16 | `using: node16` / `node12` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505983448/job/159175683501) | success | success | success | same, green |
| | **my machine** | | | | | |
| st01 | A git-ignored config file that the test reads | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907735) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st02 | A package that is only in the local `node_modules` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907288) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st03 | A git-ignored `.env` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908242) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st04 | `PYTHONPATH=src` is exported in the shell of the developer | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908010) | success | success | success | known #1098; exported variable; see #1137 |
| st05 | Script without the exec bit in git, `core.fileMode=false` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907755) | success | failure | failure | new ms6; design (ADR 0030): shared work tree; caught with --isolate |
| st06 | An empty folder that git does not keep | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907820) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st07 | A tag that was never pushed, `fetch-depth: 0` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907703) | success | success | success | known #976; comment ms_c976.md |
| st08 | `git checkout main` with a local `main` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908355) | success | failure | failure | new ms7; design (ADR 0030): shared work tree; caught with --isolate |
| st09 | `origin/main` is in the clone of the developer | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908188) | success | failure | failure | new ms7; design (ADR 0030): shared work tree; caught with --isolate |
| st10 | A nested repository that was added without `.gitmodules` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908139) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st11 | The real LFS file is on the disk, the pointer is in git | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908156) | success | success | success | known #1229; hidden change copied; see #736 |
| st12 | A tool of the developer in `~/bin` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908149) | success | success | success | design (ADR 0002); tools of the host |
| st13 | A file in the home folder: `~/.mstoolrc` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908411) | success | success | success | design (ADR 0087); real home |
| st14 | A test with the local date | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908278) | success | success | success | known #1141; time zone |
| st15 | `gh` with the login of the developer | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908266) | success | success | success | new ms2 |
| st16 | Old build output, the build step is missing | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908404) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st17 | `make` finds old output and does not build | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908050) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st18 | A git alias of the developer | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907931) | success | success | success | known #1079 |
| st19 | A new file without `git add` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908053) | success | success | success | known #1229; README: uncommitted files are tested |
| st20 | An edit that is not committed | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175907973) | success | success | success | known #1229; as st19 |
| st21 | A link to a file outside the repository | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908173) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st22 | A server that runs on the machine of the developer | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908264) | success | success | success | known #1097 |
| st23 | `.nvmrc` is git-ignored | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908125) | success | failure | failure | new ms5; design (ADR 0030): shared work tree; caught with --isolate |
| st24 | `package-lock.json` is git-ignored: `npm ci` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908157) | success | failure | failure | new ms5; design (ADR 0030): shared work tree; caught with --isolate |
| st25 | Docker action: `entrypoint.sh` without the exec bit in git | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908250) | success | failure | failure | new ms6; design (ADR 0030): shared work tree; caught with --isolate |
| st26 | A new file that `.git/info/exclude` hides | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908284) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st27 | `git update-index --skip-worktree` on a config file | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908096) | success | success | success | known #1229; see #736 |
| st28 | An image that was built only on this machine: `docker run` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908068) | success | success | success | new ms3 |
| st29 | An image that was built only on this machine: `container:` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908035) | success | success | failure | new ms3; caught with --hosted |
| st30 | A package in the user site of Python | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908441) | success | success | success | known #1192; user site of Python |
| st31 | An exported variable: `DATABASE_URL` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908115) | success | success | success | known #1098 |
| st32 | A named docker volume or container of the developer | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908470) | success | success | success | known #1233; see #1060 |
| st33 | A git-ignored folder with the name of a build folder: source in `lib/` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908171) | success | failure | failure | design (ADR 0030): shared work tree; caught with --isolate |
| st34 | `git config --local` of the developer: `user.name` and `git commit` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908476) | success | success | success | said (warning); identity warning |
| st35 | `cache: npm` and a git-ignored lock file | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908520) | success | failure | failure | new ms5; design (ADR 0030): shared work tree; caught with --isolate |
| st36 | `hashFiles` of a git-ignored file as a cache key | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506052789/job/159175908574) | success | failure | failure | new ms5; design (ADR 0030): shared work tree; caught with --isolate |
| | **services and containers** | | | | | |
| ctr01 | Service name as host in a job on the runner | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727218) | failure | failure | failure | caught |
| ctr02 | Service without `ports` in a job on the runner | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727182) | failure | failure | failure | caught |
| ctr03 | `localhost` in a job container | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727241) | failure | failure | failure | caught |
| ctr04 | Service name in a job container (right) | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727217) | success | success | success | same, green |
| ctr05 | Only a container port: the host port is random | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727302) | failure | failure | failure | caught |
| ctr06 | Health check missing: the server is not ready | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727444) | failure | failure | failure | caught |
| ctr07 | `shell: bash` in an Alpine container | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727565) | failure | failure | failure | caught |
| ctr08 | bash code in an Alpine container without `shell:` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727586) | failure | failure | failure | caught |
| ctr09 | `git` in a container: dubious ownership | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727644) | failure | failure | failure | known #1001; both fail, lci earlier (`--entrypoint ""`) |
| ctr10 | HOME in a container | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175726858) | success | success | success | same, green |
| ctr11 | Image with a normal user: no write access to the workspace | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727339) | failure | failure | failure | known #999; both fail, in another step |
| ctr12 | `docker run` makes files of root, the next step removes them | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727551) | success | success | success | known #1299; lci ran as root |
| ctr13 | `docker run` as a user, workspace not writable | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727326) | failure | failure | failure | caught |
| ctr14 | Image tag that does not exist | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727481) | failure | failure | failure | caught |
| ctr15 | `sudo` in a job container | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727674) | failure | failure | failure | caught |
| ctr16 | A step tool that the image does not have: `git`, `curl` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727632) | failure | failure | failure | caught |
| ctr17 | Postgres without a password: never healthy | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727442) | failure | failure | failure | caught |
| ctr18 | File of a docker action below its own folder: `COPY ../x` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727572) | failure | failure | failure | caught |
| ctr19 | Docker action entrypoint without the exec bit | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727581) | failure | failure | failure | caught |
| ctr20 | Two services on one host port | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727724) | failure | failure | failure | caught |
| ctr21 | `docker compose` file name or service missing | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727566) | failure | failure | failure | caught |
| ctr22 | `container:` with `env` that the step does not see: `$HOME/.npmrc` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727679) | success | success | success | same, green |
| ctr23 | `127.0.0.1` of a `docker run` without `-p` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51505997397/job/159175727594) | failure | failure | failure | caught |
| | **changes the machine** | | | | | |
| sud01 | `apt-get install` without `sudo` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744969) | not run | not run | not run | GitHub only |
| sud02 | `apt-get install` without `-y` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175745007) | not run | not run | not run | GitHub only |
| sud03 | `apt install` of an old package name | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175745170) | not run | not run | not run | GitHub only |
| sud04 | `npm install -g` without `sudo`, then `sudo` PATH: `sudo node` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175745126) | not run | not run | not run | GitHub only |
| sud05 | Write to `/usr/local/bin` without `sudo` | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175745103) | not run | not run | not run | GitHub only |
| sud06 | Write to `/etc/hosts` with `sudo echo >` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744625) | not run | not run | not run | GitHub only |
| sud07 | Port 80 as a normal user | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175745005) | not run | not run | not run | GitHub only |
| sud08 | `mkdir /opt/app` / `/app` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744958) | not run | not run | not run | GitHub only |
| sud09 | `cp` to `/root` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744916) | not run | not run | not run | GitHub only |
| sud10 | `pip install` outside a venv | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744922) | not run | not run | not run | GitHub only |
| sud11 | `corepack enable` then `pnpm` with no version | [success](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744971) | not run | not run | not run | GitHub only |
| sud12 | `sudo -E` loses PATH of GITHUB_PATH | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175744923) | not run | not run | not run | GitHub only |
| sud13 | A service of the image is stopped: `mysql`, `postgresql` | [failure](https://github.com/sankalphs/lci-difftest/actions/runs/51506002893/job/159175745137) | not run | not run | not run | GitHub only |


## Filing (orchestrator)
- #1337-#1344 (ms1 #1337, ms2 #1338, ms3 #1339, ms4 #1340, ms5 #1341, ms6 #1342, ms7 #1343, ms8 #1344). Comment #976. All repro blocks repeated on e0abca6 and 5b2d0a9 from fresh clones.
