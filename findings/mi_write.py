"""MI: writes findings/issues-mi.json, findings/mi_c*.md and findings/mi.md."""
import json, os
TAIL = """## Comment candidates

- `findings/mi_c966.md`: `eslint --cache` and `ruff` with a restored cache (`mi-persist`; GitHub 51480080434)
- `findings/mi_c1147.md`: `git show --name-only HEAD`, `git diff-tree -r HEAD`, `git log -1 -- path`, `jest --lastCommit` (`mi-min-headfiles` 51482611283, `mi-jstests` 51484342353)
- `findings/mi_c1079.md`: the global ignore file and `ruff check .` (`mi-min-homeconf` 51484008291)
- `findings/mi_c1144.md`: `~/flyway.conf` (`mi-min-homeconf` 51484008291)
- `findings/mi_c1142.md`: `~/node_modules` with --hosted (`mi-min-homeparent` 51484014252)

## Matched

- `mi-lintjs` (51479377084): eslint with `import/named`, prettier, stylelint, `tsc -b`, with restored caches. Default mode differs only in the leg of comment 966. --isolate has no difference.
- `mi-lintpy` (51478632319): mypy, black, `pytest --lf`, `--ff`, `--sw`, `--lfnf`, `coverage combine` over legs. Default mode differs only in ruff `INP001`; --isolate has no difference.
- `mi-lintphp` (51482623426): phpstan 2.1.0 with a restored `tmpDir`, 6 jobs. The markers do not prove that phpstan used the cache.
- `mi-mono` (51478646620): lerna `changed` / `ls --since`, `pnpm --filter "...[base]"`, `npm -ws`, `yarn workspaces list` / `foreach --since`, and a matrix from `git diff`; for a full, shallow, merge, edited and tagless history (made inside the job). Only times and paths differ, also with --isolate --parallel 3.
- `mi-db` (51479385333): alembic, Django, knex on postgres, SQL files in glob order, prisma, flyway, liquibase. Match in a new clone. A second shared run differs (left sqlite files and a generated merge migration): that is #1230, not reported again.
- `mi-sqlx` (51479393105): sqlx offline data, and a new migration that cargo does not see.
- `mi-jstests` (51484342353): jest `-o`, `--lastCommit`, `--changedSince`, `--findRelatedTests`, `--onlyFailures`; vitest `--changed`, `related`; full, shallow and edited history.
- By hand: `lci run --failed` with a matrix from `git diff`: a new commit gives the new legs, the run fails as it should. golangci-lint `cache clean` in one leg while another leg lints: no difference.

## Not verified

- mi2: no pull request was opened (not allowed). The evidence for the merge commit is an older pull request run of this repository (49249107151); the fixture itself ran only for `push`.
- mi1: the switches `RUBOCOP_CACHE_ROOT` and `GOLANGCI_LINT_CACHE`; other linters with a cache in the home folder.
- mi4: only prisma with sqlite was run; `flush`, `rollback --all`, `rails db:reset` and a database on a server were not.
- `rubocop --server`: the server is alive after the run (#1093), but it reported the new offense of the next commit, so there is no false green.
- A newer version of a tool behind `npx --yes <tool>`: npx took the new version in one test, no finding.
- macOS, Windows, containers.
"""
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
R = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
VER = '\n\n**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 behaves the same (same script), so this is not "(main only)".'
FOOT = '\n\nFound by differential testing (lci main e0abca6 on Linux, Ubuntu 24.04, against GitHub-hosted runners; the repro script gives the same with 5b2d0a9). Fixtures are in `fixtures/` of sankalphs/lci-difftest.\n'
def rep(f): return f'\n\n**Repro**\n\n```sh\n# in a checkout of sankalphs/lci-difftest; the script makes a new repository and a private HOME\nbash fixtures/{f}/repro.sh /tmp/{f}\n```'
I = []
def issue(key, fx, title, body): I.append({'key': key, 'fx': fx, 'title': title, 'body': body + rep(fx) + VER, 'label': 'bug'})

issue('mi1', 'mi-min-lintcache', '`rubocop` and `golangci-lint` pass a commit that breaks a rule: they keep their results in the home folder of the user, and their cache keys do not hold `.ruby-version` or the licence header file, also with --isolate and --hosted (false green)', f'''Minimal workflow (fixture `mi-min-lintcache`; the steps that install the two tools are left out here):

```yaml
on: push
jobs:
  rubocop:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: rubocop                       # .rubocop.yml has no TargetRubyVersion, so it comes from .ruby-version
  golangci:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: cd go && golangci-lint run    # goheader with "template-path: HEADER"
```

Commit 1 is clean. Commit 2 changes only `.ruby-version` (2.7 to 3.3, so `Naming/BlockForwarding` applies) and `go/HEADER` (a new year in the licence header).

**Expected (GitHub, commit 2):** {R}51478625269: both jobs fail. The runner has no cache, so each file is checked again.

**Actual (lci, commit 1 and then commit 2):**

| commit 2 with | `rubocop` | `golangci` |
|---|---|---|
| `lci run --isolate --no-cache` | **success** | **success** |
| `lci run --hosted --no-cache` | **success** | **success** |
| `--isolate`, `~/.cache/rubocop_cache` and `~/.cache/golangci-lint` removed | failure | failure |

`parity` is `complete` and `warnings` is empty. The command line is no help: both tools read their result cache from `~/.cache`, and neither key has the file that changed. Any earlier `rubocop` or `golangci-lint run` of the user with the same path fills these folders; here the lci run of commit 1 did.

**Design:** ADR 0087 gives the steps the home folder of the user, and ADR 0144 says that a guard cannot know which file there is a cache. #1122 (`go test`) is the same class with another tool. For these two there is a clean switch, which keeps the downloads of the user: `RUBOCOP_CACHE_ROOT` and `GOLANGCI_LINT_CACHE` can point into the temp folder of the leg (not tested), or `lci run --hosted` could at least warn when such a folder exists.

**Likely cause:** no code in `internal/runner` sets a cache folder for these tools; the steps get the real `HOME`.''')

issue('mi2', 'mi-min-prparent', '`lci run --event pull_request`: `HEAD^1` is the commit before the last one, not the base branch, so the usual "what did this pull request change" step (`fetch-depth: 2`, `git diff HEAD^1`) tests only the last commit (false green)', f'''Minimal workflow (fixture `mi-min-prparent`):

```yaml
on: [push, pull_request]
jobs:
  changed:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
        with: {{fetch-depth: 2}}          # a pull request tests the merge commit: HEAD^1 is the base branch
      - run: |
          for p in $(git diff --name-only HEAD^1 HEAD | cut -d/ -f1 | grep -xE 'core|docs' | sort -u); do
            echo "test $p"; sh $p/test.sh
          done
```

Branch `feat` has two commits: "break core" and then "docs".

**Expected (GitHub):** in a pull request HEAD is the merge commit. A pull request run of this repository with the same checkout shows it: {R}49249107151 has 3 words in `git rev-list --parents -n1 HEAD`, `HEAD^1` is `base.sha`, `HEAD^2` is `head.sha`, and `git diff --name-only HEAD^1 HEAD` lists all files of the pull request. So `core` is tested and the job fails. (The fixture itself ran on GitHub only for `push`, {R}51479401005, as no pull request was opened for this report.)

**Actual (lci):**

| command | tested | exit | warnings |
|---|---|---|---|
| `lci run --event pull_request` | `docs` | **0** | "reads git history (HEAD^), but actions/checkout fetches 1 commit" (wrong here: the depth is 2, see #1154) |
| `lci run --event pull_request --isolate` | `docs` | **0** | none |
| the same with a local merge commit of `main` and `feat` as HEAD | `core docs` | 1 | none |

`parity` is `complete`. Tools that get `HEAD^1` as their base (`pnpm --filter "...[HEAD^1]"`, `lerna --since HEAD^1`, `jest --changedSince=HEAD^1`) should be hit in the same way (not run in a pull request).

**Design:** ADR 0111 says that the synthetic pull request has `github.sha` = HEAD and offers `--pr <n>` for the real merge commit. That needs an open pull request, and a message of lci recommends the plain form ("to run what a pull request runs: lci run --event pull_request", `internal/cli/cmd_run.go`). The run does not say that HEAD has another parent than on GitHub. #1149 is the same event with an empty `base.sha`. Possible:

- with `--isolate`, make the merge in the clone of the leg (`git merge-tree --write-tree origin/<base> HEAD`, then `git commit-tree` with both parents) and check that out. A conflict is then found too: GitHub starts no run for it;
- in the shared mode, warn when a `run:` step has `HEAD^1`, `HEAD^2`, `HEAD^` or `HEAD~1` in a `pull_request` run without `--pr`.

**Likely cause:** `internal/planner/plan.go` / `internal/planner/replay.go` (`GithubRef`, HEAD as the tested commit without a replay), and `internal/shims/fresh.go`, which checks out that commit.''')

issue('mi3', 'mi-min-lintconf', '(enhancement) Linter settings in the home folder of the user (`~/.rubocop.yml`, `~/.golangci.yml`, `~/.config/ruff`, `~/.config/mypy`, `~/.pylintrc`, ...) are used when the project has none: 9 linters pass with --hosted, 8 with --isolate (false green)', f'''Minimal workflow (fixture `mi-min-lintconf`; the project has no settings for any of these tools and one offense for each):

```yaml
on: push
jobs:
  python:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: actions/setup-python@v6
        with: {{python-version: '3.12'}}
      - run: pip install ruff==0.8.4 mypy==1.14.0 black==24.10.0 pylint==3.3.3 yamllint==1.35.1
      - run: ruff check app.py       # and mypy, black --check, pylint, yamllint
  other:                             # rubocop, rustfmt --check, golangci-lint run, prettier --check
    ...
```

**Expected (GitHub):** {R}51480487709: all nine tools fail, both jobs are red. The home folder of the runner has no such file.

**Actual (lci), exit code of each tool:**

| tool | file of the user | GitHub | `--isolate` | `--hosted` |
|---|---|---|---|---|
| rubocop | `~/.rubocop.yml` | 1 | **0** | **0** |
| golangci-lint | `~/.golangci.yml` | 1 | **0** | **0** |
| ruff | `~/.config/ruff/ruff.toml` | 1 | **0** | **0** |
| mypy | `~/.config/mypy/config` | 1 | **0** | **0** |
| black | `~/.config/black` | 1 | **0** | **0** |
| pylint | `~/.pylintrc` | 20 | **0** | **0** |
| yamllint | `~/.config/yamllint/config` | 1 | **0** | **0** |
| rustfmt | `~/.config/rustfmt/rustfmt.toml` | 1 | **0** | **0** |
| prettier | `~/.prettierrc` | 1 | 1 | **0** |

`~/.prettierrc` is the only one that needs `--hosted`. With `--hosted` the whole run has `ok: true`, `parity: complete` and no warning. prettier takes the file there because the workspace is below the home folder (`~/work/<repo>/<repo>`), so home is a parent folder. With an empty home folder lci gives the result of GitHub.

**Design:** ADR 0087 gives the steps the real home folder. #1098 (exported variables, `~/.npmrc`) and #1079 (global git config) are the same question for other settings; neither names linters. Possible: a warning before the run that names the settings files that exist in the home folder and belong to a tool that a `run:` step calls, or empty values for the ones with a switch (`GIT_CONFIG_GLOBAL` has this since ADR 0139).

**Likely cause:** `internal/runner` passes `HOME` and `XDG_CONFIG_HOME` as they are, and no warning looks at them.''')

issue('mi4', 'mi-min-devdb', 'Default (shared) mode: `prisma migrate reset --force` in a job empties the ignored `dev.db` of the user, and a job without `DATABASE_URL` takes it from the ignored `.env`, both without a warning (data loss, false green)', f'''Minimal workflow (fixture `mi-min-devdb`); `.env` and `*.db` are in `.gitignore`, `schema.prisma` has `url = env("DATABASE_URL")`:

```yaml
on: push
jobs:
  status:                 # planted: no DATABASE_URL in the workflow
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: npm i --no-save prisma@6.1.0
      - run: npx prisma migrate deploy
  reset:                  # a fresh database for the tests
    runs-on: ubuntu-latest
    env: {{DATABASE_URL: "file:./dev.db"}}
    steps:
      - uses: actions/checkout@v5
      - run: npm i --no-save prisma@6.1.0
      - run: npx prisma migrate reset --force
```

**Expected (GitHub):** {R}51482617540: `status` fails (`Error code: P1012`, `Environment variable not found: DATABASE_URL`), `reset` passes and makes a new file.

**Actual (lci):** the developer has `.env` with `DATABASE_URL="file:./dev.db"` and a `prisma/dev.db` with one row:

| command | `status` | `reset` | rows in the `dev.db` of the user after it |
|---|---|---|---|
| `lci run --isolate` | failure | success | 1 |
| `lci run --job reset` | - | success | **0** |
| `lci run --job status` | **success** | - | 0 |

`ok` is true and `warnings` is empty in both shared runs. In the `status` case the command ran against the database that `.env` names. That could also be one on another machine (not tested).

Django (`db.sqlite3`) and Rails (`storage/development.sqlite3`) also put a sqlite file in the repository folder by default. When git ignores the file, it cannot be restored from git. The same is to be expected of `knex migrate:rollback --all`, `manage.py flush` and `rails db:reset` (not run).

**Design:** one working tree for all jobs is ADR 0030, and the README says that a file of one job is there in the next job. It does not say that a job can destroy an ignored file that the user made before the run. #1230 is about stale state of an earlier run, not about data of the user. Possible: compare size and time of the ignored files that were there before the run (lci lists them already for the warning about left files) and name each one that a step changed or removed; warn before the first run when `.env` or a `*.db` / `*.sqlite3` file is ignored and a step calls a database tool; point to `--isolate`.

**Likely cause:** `internal/cli/cache.go` `leftFilesWarning` looks only at new ignored files and only after a failed run.''')
json.dump(I, open('findings/issues-mi.json', 'w'), indent=1, ensure_ascii=False)

C = {}
C[966] = f'''**The same with the result caches of linters: `eslint --cache` and `ruff` take a file as checked when its time and size did not change**

Fixture `mi-persist`: the jobs restore `.c` (the caches of eslint and ruff) with `actions/cache` and `restore-keys`. Commit B removes an export that `src/a.js` still imports (`import/named`), and deletes `pkg/__init__.py` (`INP001` for each file of the package).

- GitHub, commit B, cache restored from the prefix key: {R}51480080434. The new checkout gives each file a new time, so both tools check all files: `eslint` fails, `ruff` reports 2 offenses.
- `lci run --isolate --actions-cache persist`, commit A and then B: **`eslint` passes** (`a.js` kept its old time in the reused slot), `ruff` reports 1 offense of 2. Without the restored cache lci has the result of GitHub.

In the shared mode the first run is enough: job 2 restores what job 1 saved (fixture `mi-lintjs`, leg `export`: GitHub {R}51479377084 fails, lci passes; fixture `mi-lintpy`, leg `init`: 2 offenses in {R}51478632319, lci 1).

prettier, stylelint, `tsc -b` and mypy gave the result of GitHub in `mi-lintjs` and `mi-lintpy`, and phpstan in `mi-lintphp`; these were not run with `persist`.

Repro: `bash fixtures/mi-persist/repro.sh /tmp/mi-persist`'''
C[1147] = f'''**Plain git commands that also need more than one commit and give no warning: `git show --name-only HEAD`, `git diff-tree -r HEAD`, `git log -1 -- <path>`; and `jest --lastCommit`**

After a checkout with depth 1 the commit has no parent. `git show --name-only HEAD` then lists every file of the repository, and `git diff-tree --no-commit-id --name-only -r HEAD` (the usual snippet for "files of the last commit") prints nothing. Fixture `mi-min-headfiles`: commit 1 breaks `core`, commit 2 changes only `docs`.

| step | GitHub ({R}51482611283) | `lci run` | `lci run --isolate` |
|---|---|---|---|
| packages from `git show --name-only --format= HEAD` | `core docs`, failure | `docs`, **success** | `core docs`, failure |
| packages from `git diff-tree --no-commit-id --name-only -r HEAD` | none | `docs` | none |
| `git log -1 --format=%s -- core` | the subject of HEAD | the subject of commit 1 | the subject of HEAD |
| `npx jest --lastCommit` (fixture `mi-jstests`) | all tests, failure ({R}51484342353) | only the test of the last commit, **success** | all tests, failure |

`warnings` is empty in the shared run. The branch has one commit on GitHub; a checkout with depth 1 looks the same there for a longer history. `historyRe` in `internal/cli/gitwarn.go` could also have `git show` / `git diff-tree` with `--name-only`, `--name-status` or `--stat`, `git log` with a path or `--since`, `git blame` and `--lastCommit`.

It also has one match too many, by reading the expression: `HEAD[~^]` matches `HEAD^{{tree}}` and `HEAD^{{commit}}`, which need no history (not run; see #1154).

Repro: `bash fixtures/mi-min-headfiles/repro.sh /tmp/mi-headfiles`'''
C[1079] = f'''**The global ignore file also hides committed files from linters: `ruff check .` passes**

ruff skips what git ignores, and it reads `~/.config/git/ignore` for that. A developer who has `scripts/` there gets no check of a committed `scripts/x.py`. Fixture `mi-min-homeconf`, job `ruff` (planted: an unused import in `scripts/x.py`):

- GitHub: {R}51484008291 fails.
- `lci run --isolate` and `lci run --hosted` with that ignore file: **success**, no warning. With an empty home folder: failure.

The git config of the leg (ADR 0139) does not help here: ruff reads the file itself. Other tools that follow the ignore rules of git (`rg`, `fd`, biome) were not run.

Repro: `bash fixtures/mi-min-homeconf/repro.sh /tmp/mi-homeconf`'''
C[1144] = f'''**One more: `mvn flyway:migrate` uses `~/flyway.conf` of the developer, so a job without a database URL migrates the database of the developer**

Fixture `mi-min-homeconf`, job `fly` (planted: no URL in the workflow or in `pom.xml`):

- GitHub: {R}51484008291 fails with `Unable to connect to the database. Configure the url, user and password!`.
- `lci run --isolate` and `lci run --hosted` with a `~/flyway.conf`: **success**, and the table is made in the database that this file names. No warning.

Java takes the home folder from the user database, so a private `HOME` does not change it; the repro sets `-Duser.home`.

Repro: `bash fixtures/mi-min-homeconf/repro.sh /tmp/mi-homeconf`'''
C[1142] = f'''**The same with `--hosted`: the workspace is `~/work/<repo>/<repo>`, so the home folder is a parent folder and a `~/node_modules` of the user is found**

Fixture `mi-min-homeparent`: the job runs `node t.js`, which requires `ms`, and the workflow has no `npm ci`.

- GitHub: {R}51484014252 fails (`Cannot find module 'ms'`).
- After `npm i ms` was run in the home folder: `lci run --hosted` **passes**, no warning; `lci run --isolate` and `lci run` fail.

`--hosted` is the mode that should be closest to `ubuntu-latest`. prettier takes `~/.prettierrc` in the same way (fixture `mi-min-lintconf`). By the lookup rules of the tools, `~/package.json`, `~/go.work`, `~/.editorconfig` and `~/tsconfig.json` are candidates too (not run). Possible: a warning of `--hosted` that names such files in the home folder.

Repro: `bash fixtures/mi-min-homeparent/repro.sh /tmp/mi-homeparent`'''
for n, t in C.items(): open(f'findings/mi_c{n}.md', 'w').write(t + FOOT)

tail = TAIL
md = '# MI: tools that decide from earlier state (Linux)\n\nlci main e0abca6, Ubuntu 24.04. Each repro script was also run with 5b2d0a9: none is "(main only)". Not run with 5b2d0a9: `jest --lastCommit` (comment 1147) and the shared-mode cases of `mi-lintjs` and `mi-lintpy` (comment 966).\n\n'
for x in I: md += f"## {x['key']}. {x['title']}\n\n{x['body']}\n\n"
open('findings/mi.md', 'w').write(md + tail)
