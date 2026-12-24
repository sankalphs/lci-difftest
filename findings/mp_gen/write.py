"""Writes findings/issues-mp.json and findings/mp_c1048.md."""
import json, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
U = 'https://github.com/sankalphs/lci-difftest/actions/runs/'
FOOT = 'Found by differential testing on Linux; fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.'


def clone(fx):
    return f'git clone -q -b fx/{fx} --single-branch https://github.com/sankalphs/lci-difftest.git r && cd r\ngit branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{fx}\n'


I = []


def issue(key, fx, title, body, repro, ver):
    assert len(title) <= 256, (key, len(title))
    I.append({'key': key, 'fx': fx, 'title': title, 'body': body.strip() + '\n\n**Repro**\n\n```sh\n' + clone(fx) + repro.strip() + '\n```\n\n**Versions:** ' + ver + '\n\n' + FOOT, 'label': 'bug'})


issue('mp1', 'mp-min-comppost',
      'Post step of a composite (or docker) action: GitHub reads its action.yml again and fails the job when a step removed or broke it (`git checkout --orphan gh-pages && git rm -rf .`); lci runs the post and is green (false green)',
      f'''
A docs or release job sets up its tools with a local composite action and then switches the work tree to another branch:

```yaml
# .github/actions/setup/action.yml
runs:
  using: composite
  steps:
    - uses: actions/setup-node@v5
      with: {{ node-version: 24, package-manager-cache: false }}
```

```yaml
on: push
jobs:
  setup:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./.github/actions/setup
      - run: |
          git checkout -q --orphan gh-pages
          git rm -rfq .
          echo "<h1>docs</h1>" > index.html
```

**Expected (GitHub):** {U}51499960337. All steps pass, then `Post Run ./.github/actions/setup` fails the job: `Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '.../.github/actions/setup'. Did you forget to run actions/checkout before running your local action?` The same for

- `cache`: a composite with `actions/cache` inside,
- `outer`: a composite that only calls another local composite with one `run:` step, so there is no post script at all,
- `skipped`: the inner `actions/setup-node` has `if: false`,
- `broken`: a later step leaves an `action.yml` that is not valid YAML (`runs: [`).

**Actual (lci):** these five jobs are `success`, no gap, no warning. The controls match GitHub: `runonly` (only `run:` steps) and `upload` (`actions/upload-artifact`) get no post step and pass, `kept` (nothing removed) passes, `node` (JavaScript action with a post) and `nested` (a composite with that action) fail in both.

A docker action with `post-entrypoint` has the same difference (fixture `mp-docker`, job `gone`, {U}51500626011): after `mv base base2` GitHub fails `Post Run ./base`, lci (`--isolate`) runs the post script and passes.

**Design:** #510 made lci read action.yml again for the post of a local node action. This is the rest of it.

**Likely cause:** `internal/runner/action.go`: `reloadPost` returns at once for docker posts and for posts of shims, and `runGroupPost` does not read the action file of the composite itself. A composite whose inner actions registered no post gets no post step, so there is no place for the check.
''', '''
lci run --json --no-cache --isolate                       # setup, cache, outer, skipped, broken: success
lci run --json --no-cache --job ci.yml/broken             # default mode: success; edits .github/actions/setup/action.yml in this clone
''', 'lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04). Same with `--isolate` (all jobs) and in default mode (job `broken`).')

issue('mp2', 'mp-min-postcond',
      'Post step of a composite action: after one inner post fails, lci gives the next inner posts the failed status (`failure()` runs, `success()` is skipped, `job.status` is `failure`); on GitHub they still see success',
      f'''
`comp` calls three actions that differ only in `post-if`, then one whose post fails (posts run last first):

```yaml
# comp/action.yml
runs:
  using: composite
  steps:
    - uses: ./onfail      # post-if: failure()
    - uses: ./onok        # post-if: success()
    - uses: ./status      # post-if: job.status == 'failure'
    - uses: ./plain       # post-if: always(); its post exits 1
      with: {{ fail: post.js }}
```

```yaml
on: push
jobs:
  incomp:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./comp
```

**Expected (GitHub):** {U}51499968167. After the failed post of `plain`, only the post of `onok` runs, and it reads `job.status` = `success`. The job fails when the whole post step is done.

**Actual (lci):** the posts of `status` and `onfail` run, the post of `onok` does not. The job fails too. So a cache or upload action with `post-if: success()` does not save, and a clean-up or notify action with `post-if: failure()` runs, other than on GitHub.

Controls that match: the same four actions as job steps (job `injob`: `status` and `onfail` run in both), and a second composite whose post runs after the failed one (job `two`: `c1` sees `failure` in both).

**Likely cause:** `internal/runner/action.go:runStage` takes `lr.status()` for each post. In `runGroupPost` the failed inner post has already set the leg to failed; on GitHub the inner posts are steps of one post step, and the job status changes when that step ends.
''', '''
lci run --json --no-cache                                 # also with --isolate
grep -rhE 'DIFF::comp-.*post.js=ran' .git/lci/runs/       # lci: plain, status, onfail; GitHub: plain, onok
''', 'lci main e0abca6 and 5b2d0a9 (there `status` and `onfail` run too), Linux (Ubuntu 24.04), default mode and `--isolate`.')

issue('mp3', 'mp-min-genbad',
      'A local action that an earlier step generates with an action.yml that GitHub cannot load (YAML error, unknown key, `secrets` in it) is skipped as `unsupported:local-action-missing` and the job is green (false green)',
      f'''
```yaml
on: push
jobs:
  badyaml:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: mkdir -p act && cp tpl/badyaml.yml act/action.yml      # stands for a generator
      - uses: ./act
```

`tpl/badyaml.yml` starts with `name: gen: x`. Repositories that build their action.yml from a template, or test a scaffolding tool, have this form.

**Expected (GitHub):** {U}51500725999. `./act` fails with `Failed to load .../act/action.yml` in the jobs `badyaml`, `unknownkey` (`main:` next to `using: composite`) and `badexpr` (`${{{{ secrets.T }}}}` in a `run:` of the action).

**Actual (lci):** the step is skipped with the gap `unsupported:local-action-missing`, exit 0 for these jobs, `success`. The file is there; it is broken. The controls match: `good` runs, `noshell` (no `shell:` on the `run:` step) fails.

**Design:** ADR 0027 makes a missing file a gap, but this file is there when the step runs. When it is there at plan time already, lci fails the step as GitHub does. So in default mode the second run in the same clone is red: the first one left `act/action.yml` in the work tree.

**Likely cause:** `internal/runner/step.go:appearedAction` returns the old plan step when `ReadLocalActionOn` gives an error. Its reason is still "missing", `localActionMissing` says no, so the step falls through to `notRun`.
''', '''
lci run --json --no-cache --job ci.yml/badyaml,ci.yml/unknownkey,ci.yml/badexpr --isolate     # success, gap
lci run --json --no-cache --job ci.yml/badyaml,ci.yml/unknownkey,ci.yml/badexpr               # the same (in a clone where act/ does not exist yet)
''', 'lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), default mode and `--isolate`, each in a fresh clone.')

issue('mp4', 'mp-min-selfref',
      'A repository that calls its own action or reusable workflow by its own branch (`uses: owner/repo/path@<this branch>`, `remote_actions: true`): lci tests the old commit of the server, GitHub the pushed one: a breaking commit is green (false green)',
      f'''
```yaml
# .lci.yml: remote_actions: true
on: push
jobs:
  action:
    runs-on: ubuntu-latest
    steps:
      - uses: sankalphs/lci-difftest/.github/actions/greet@fx/mp-min-selfref          # own repository, own branch
  call:
    uses: sankalphs/lci-difftest/.github/workflows/lib.yml@fx/mp-min-selfref
```

Repositories with shared actions often test them in this form (`@main` in the workflows of `main`).

**Expected (GitHub):** the push moves the branch first, so the run uses the new commit.

- good state: {U}51500737351, success
- commit that renames the input `who` of the action and empties the default of the called workflow: {U}51500995204, both jobs fail
- back to the good state: {U}51501157235, success

**Actual (lci):** with the breaking commit local and not pushed, `lci run` is `ok: true`, exit 0, `gaps` and `warnings` empty, also with `--isolate`. The other way round too: with the broken commit on the server and the fix local, both jobs fail (false red). So the check before the push always tests the commit before this one.

**Design:** ADR 0093 resolves the ref with `git ls-remote`, which is right for every other repository and branch. When the ref names the repository of the run and the branch that the run is for, the commit of the run is what GitHub will use after the push. A warning in that case would already help.

**Likely cause:** `internal/remote` does not compare owner/repo and the ref with the repository and `github.ref` of the run.
''', '''
sed -i 's/{ who: {/{ name: {/' .github/actions/greet/action.yml
sed -i "s/default: world/default: ''/" .github/workflows/lib.yml
git -c user.name=t -c user.email=t@example.invalid commit -qam "rename the input"
lci run --json --no-cache                                 # exit 0, both jobs success; also with --isolate
''', 'lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), default mode and `--isolate`.')

issue('mp5', 'mp-min-ignoreddist',
      'A local action whose `runs.main` is git-ignored (`dist/` built but not committed) passes in default mode without a warning; GitHub fails with "File not found: dist/index.js" (false green; #374 covers only an ignored action.yml)',
      f'''
The classic mistake in a repository with a JavaScript action: `dist/` is in `.gitignore` (or in the global one), the developer has built it, the commit does not have it.

```yaml
# action.yml: runs: {{ using: node24, main: dist/index.js }}      .gitignore: dist/ and node_modules/
on: push
jobs:
  bundle:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - uses: ./
```

**Expected (GitHub):** {U}51500731890. `bundle` fails with `File not found: '.../dist/index.js'`; `nobundle` (`require` of a package that is only in the ignored `node_modules`) and `composite` (a `run:` step of the action starts an ignored script) fail too.

**Actual (lci):** default mode: all three jobs `success`, exit 0, no gap, no warning. `--isolate` fails all three as GitHub does.

**Design:** jobs share the work tree by default (README, ADR 0030), so a `run:` step can read ignored files. But the action file itself is an exception since #374 (ADR 0141): an ignored action.yml fails "also in the shared workspace", because no commit has it. `runs.main`, `runs.pre` and `runs.post` are loaded by the runner in the same way, and their paths are known before the step starts. The two other jobs show the wider case; they need no more than `--isolate`.

**Likely cause:** `internal/runner/step.go:ignoredAction` checks only `action.yml`, `action.yaml` and `Dockerfile`.
''', '''
npm run --silent build                                    # makes the ignored dist/index.js
git status --short                                        # empty
lci run --json --no-cache --job ci.yml/bundle             # success
lci run --json --no-cache --job ci.yml/bundle --isolate   # failure, as on GitHub
''', 'lci main e0abca6 and 5b2d0a9, Linux (Ubuntu 24.04), default mode only.')

json.dump(I, open(R + '/issues-mp.json', 'w'), indent=1, ensure_ascii=False)
open(R + '/mp_c1048.md', 'w').write(f'''One more form with the same result (lci main e0abca6 and 5b2d0a9, Linux, default mode and `--isolate`): a composite step with a path that starts with `../`.

```yaml
# up/action.yml
runs:
  using: composite
  steps:
    - uses: ../sub/deep
```

GitHub cannot load the action and the step `./up` fails: `(Line: 4, Col: 13): Expected format {{org}}/{{repo}}[/path]@ref. Actual '../sub/deep'` ({U}51502316048, job `dotdot`). lci skips the inner step as a gap (`unsupported:invalid-step`) and `./up` and the job are green. `../` is what people write when they expect a path relative to the action. Fixture `mp-min-paths`.

{FOOT}
''')
print([(i['key'], len(i['title'])) for i in I])
