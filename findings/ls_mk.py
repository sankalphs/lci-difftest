"""Write issues-ls.json and ls_c*.md. The repro blocks come from one place (R), so ls_repro.py runs them as written."""
import json,os
H=os.path.dirname(os.path.abspath(__file__)); U='https://github.com/sankalphs/lci-difftest/actions/runs/'
def pre(f): return f'''git clone -q --single-branch -b fx/{f} https://github.com/sankalphs/lci-difftest.git r && cd r
git branch --unset-upstream && git update-ref -d refs/remotes/origin/fx/{f}
'''
V="**Versions:** lci main e0abca6, Linux (Ubuntu 24.04). 5b2d0a9 and the branch batch/13 (8d724e65) behave the same, so this is not \"(main only)\".\n"
C="Linux only (Ubuntu 24.04), lci main e0abca6; 5b2d0a9 and the branch batch/13 (8d724e65) behave the same.\n"
def sh(t): return '**Repro**\n\n```sh\n'+t+'```\n\n'
def yml(f,a=None,b=None):
    s=open(f'{H}/../fixtures/{f}/.github/workflows/ci.yml').read().rstrip('\n')
    return '```yaml\n'+s+'\n```\n\n'
I=[]
def add(k,fx,title,body): assert len(title)<=256,(k,len(title)); I.append(dict(key=k,fx=fx,label='bug',title=title,body=body))
add('ls1','ls-min-importgpg, ls-min-gpghome',
"Release jobs work on the user's real `~/.gnupg`, also with --isolate and --hosted: the clean-up of `ghaction-import-gpg` deletes their only secret key (data loss, run green, no warning), and a signature check passes with keys that GitHub does not have",
"""**1. Loss of the secret key.** Minimal workflow (fixture `ls-min-importgpg`; `.lci.yml` has `remote_actions: true`):

"""+yml('ls-min-importgpg')+f"""**Expected (GitHub):** {U}51578756618: green. The key is gone after the job, with the machine.

**Actual (lci):** the release key is often the key of the maintainer who runs lci (`--secret LS_GPG_KEY`). The post step of the action runs `gpg --delete-secret-keys` and `--delete-keys` and stops the gpg-agent. That is right on GitHub. Here it removes **the key from the keyring of the user**: 1 secret key before the run, 0 after it. `ok: true`, `warnings: []`, `gaps: []`. The same with a `run:` step that cleans up with `gpg --batch --yes --delete-secret-and-public-key "$FPR"` (job `release` of the second fixture), so the action is not needed for it.

The action also replaces `~/.gnupg/gpg-agent.conf`, when a passphrase is given. After the run the user has `max-cache-ttl 31536000` and `allow-preset-passphrase` in place of their own settings, so their agent can keep a passphrase for a year.

**2. Wrong result.** Fixture `ls-min-gpghome`:

"""+yml('ls-min-gpghome')+f"""| job | GitHub ({U}51577317610) | lci, empty `~/.gnupg` | lci, the user has a key and knows the new maintainer |
|---|---|---|---|
| `verify` | **failure**, `Can't check signature: No public key` | failure | **success** (false green) |
| `release` | success | success | **failure**: `gpg --detach-sign` takes the first secret key, the one of the user (false red) |

The default mode, `--isolate` and `--hosted` give the same. The `verify` case is an everyday one: the person who signs is the person who runs lci, so the missing line in `KEYS` shows only on GitHub. With `--parallel 4` the legs of a matrix share one keyring too: each leg sees the keys of the others, and in the second run `--quick-gen-key` fails with "already exists".

**Related:** #1164 (login files are overwritten; it lists that a new key stays in the keyring), #1144 (publish with the login of the user). Neither has the deletion, the changed agent settings or the false green of `--verify`.

**Design:** ADR 0030 and ADR 0087 leave `HOME` as the home folder of the user, and ADR 0144 puts back a short list of files. No ADR names `~/.gnupg`.

**Possible fix:** unlike `~/.cargo`, nothing in `~/.gnupg` is a cache that a job wants. When a job calls `gpg` or a GPG action and the user has not set `GNUPGHOME`, give the leg an empty `GNUPGHOME` with a short path (a socket path has at most 107 bytes, see #1211). Or copy the folder before the run and put it back, as `homeFilePaths` does for the git config. At least warn before the run when a job deletes keys.

**Likely place:** `internal/runner/homefiles.go`, `homeFilePaths` (no `.gnupg`).

"""+sh('''export HOME="$PWD/home"; mkdir -p "$HOME/.gnupg"; chmod 700 "$HOME/.gnupg"            # a private home, no key of yours is touched
git config --global user.name me; git config --global user.email me@example.invalid
echo 'default-cache-ttl 60' > "$HOME/.gnupg/gpg-agent.conf"                            # a setting of the user
O="--batch -q --pinentry-mode loopback --passphrase pw-dummy"
gpg $O --quick-gen-key "me <me@example.invalid>" ed25519 sign never                    # the only key of the user
git clone -q --single-branch -b fx/ls-min-importgpg https://github.com/sankalphs/lci-difftest.git r && cd r
export LS_GPG_KEY="$(gpg $O --armor --export-secret-keys me@example.invalid)"
gpg --list-secret-keys --with-colons | grep -c ^sec                                    # 1
lci run --json --isolate --secret LS_GPG_KEY | jq -c '[.ok, .result.warnings, .result.gaps]'     # [true,[],[]]
gpg --list-secret-keys --with-colons | grep -c ^sec                                    # 0
cat "$HOME/.gnupg/gpg-agent.conf"; echo                                                 # the settings of the action
# second fixture
cd .. && unset LS_GPG_KEY
gpg --batch -q --passphrase '' --quick-gen-key "me <me@example.invalid>" ed25519 sign never
git clone -q --single-branch -b fx/ls-min-gpghome https://github.com/sankalphs/lci-difftest.git v && cd v
gpg -q --import new.pub.asc                                                            # the user knows the new maintainer
lci run --json --isolate --no-cache | jq -c '[.result.jobs[] | [.id, .status]]'        # verify success, release failure
gpgconf --kill all
''')+V)
add('ls2','ls-min-taskgate',
"task_cache: tools that read the commits or the network by themselves (`commitlint`, `npm audit`) do not turn it off: the pass of another commit is reused for a bad commit message, and `lci status` says \"ready\" (false green)",
"""Minimal workflow (fixture `ls-min-taskgate`; the title of the pushed commit is `fixture ls-min-taskgate`, which the convention refuses):

"""+yml('ls-min-taskgate')+"""```yaml
# .lci.yml
task_cache:
  - job: ci.yml/message
    inputs: [package.json, package-lock.json]
  - job: ci.yml/audit
    inputs: [package.json, package-lock.json]
```

"""+f"""**Expected (GitHub):** {U}@TASK@: job `message` fails (`type may not be empty`).

**Actual (lci):** after a pass of a commit `fix: x`, the run of the pushed commit is `ok: true`: `task cache: ci.yml/message: hit: reused the pass of run ... (3 input files unchanged)`, and `lci status --local` prints `post   ready`. With `--no-cache` the job fails, as on GitHub.

`audit` is a hit too. A new advisory for the same lock file is then not seen in later commits, as long as the lock file does not change (the change of the advisory itself was not simulated).

**Why it matters:** no `inputs:` list can name the message of a commit, the history or the advisory database. For `git log` or `curl` in the script lci sees this and turns the task cache off for the job (`off: step 2 runs git`). README: "lci turns it off, and the job runs, when the job [...] runs `git`, `curl`, `docker` or a publish command". A user can take from this that lci finds such jobs.

**Design:** ADR 0103 says that lci cannot see a program "by a name not on the known list". So this is a request for a longer list, not a break of the contract. `npm`, `pnpm`, `yarn` and `cargo` are on the list, but only with `publish`.

**Likely place:** `internal/runner/taskcache.go:83`, `taskCmdRE`. Candidates: `(npm|yarn|pnpm|cargo|bun)\\s+(npm\\s+)?audit`, `pip-audit`, `osv-scanner`, `govulncheck`, `trivy`, `grype`, `commitlint`, `gitlint`, `cz check`, `gitleaks detect` (`gitleaks git` matches the word `git` already), `pre-commit run --from-ref`, `git-cliff`, `semantic-release`, `changeset status`. Only `commitlint` and `npm audit` were tested; the others follow from the pattern.

"""+sh(pre('ls-min-taskgate')+'''echo b >> app.txt && git -c user.name=t -c user.email=t@example.invalid commit -qam "fix: x"
lci run --json | jq -c '[.ok, .result.warnings]'         # true; miss, miss: both jobs run
git reset -q --hard HEAD~1 && git log -1 --format=%s     # fixture ls-min-taskgate: the title that GitHub refuses
lci run --json | jq -c '[.ok, .result.warnings]'         # true; hit, hit
lci status --local                                       # post   ready
lci run --json --no-cache | jq -c '[.ok, (.result.failures[] | [.job, .step])]'    # false, ci.yml/message
''')+V)
add('ls3','ls-min-visibility',
"A job or step with `if: github.event.repository.visibility == 'public'` (or `github.repository_visibility`) is skipped without a warning or gap, because lci does not know the value: the code scan never runs and `lci status` says \"ready\" (false green)",
"""Minimal workflow (fixture `ls-min-visibility`; `app.py` has the planted `eval(`):

"""+yml('ls-min-visibility')+f"""**Expected (GitHub):** {U}51578988984: `scan` and `scan-step` run and fail. `DIFF::values=[public][public][false][false]`.

**Actual (lci, default mode, --isolate and --hosted without a token):** exit 0. `scan` is `skipped`, the step of `scan-step` is skipped, `DIFF::values=[][][][]`. `warnings: []`, `gaps: []`, parity `complete`, `lci status --local` prints `post   ready`.

**When it happens:** security jobs often have this condition, because code scanning, the dependency review and attestations are free for public repositories only. The other way round, a job with `if: github.event.repository.private` is skipped in a private repository (from reading, no private repository was tested). `github.actor` is empty as well (GitHub gives the name), so `if: github.actor == 'release-bot'` has the same effect.

**Design:** ADR 0085 says that the actor and `github.repository_visibility` are empty without `--hosted` and a token, since lci stays offline. The issue is not the empty value but that nothing tells the user about it. lci does tell them for an unknown `vars.X` (#372: gap) and, since #1349, that is asked for a missing `secrets.GITHUB_TOKEN`.

**Possible fix:** when an `if:` reads one of the fields that `Identity` would fill (`github.actor`, `github.triggering_actor`, `github.actor_id`, `github.repository_id`, `github.repository_owner_id`, `github.repository_visibility`, `github.event.repository.*` and `github.event.sender.*` that are not in the payload) and there is no identity, add a warning, and a gap when the condition is false. The hint can name `--hosted --secret GITHUB_TOKEN`. A key such as `repository: {{visibility: public}}` in `.lci.yml` would work without a token.

**Likely place:** `internal/runner/event.go`, `basePayload` (`repo` has only `full_name`, `default_branch`, `name` and `owner`), and `internal/runner/identity.go`, `visibility()` (`""` without the API).

"""+sh(pre('ls-min-visibility')+'''lci run --json | jq -c '[.ok, .result.warnings, .result.gaps, .result.parity, [.result.jobs[] | [.id, .status]]]'
lci status --local                                       # post   ready
''')+V)
add('ls4','ls-min-javagpg',
"(enhancement) setup-java: `gpg-private-key` is not imported and only a note in `result.shimmed` says so: the signing step fails with \"No secret key\", or signs the release with the personal key of the user (false red, or green with the wrong signer)",
"""Minimal workflow (fixture `ls-min-javagpg`):

"""+yml('ls-min-javagpg')+f"""**Expected (GitHub):** {U}51577791884: green. setup-java imports the key and removes it in its post step.

**Actual (lci; default mode, `--isolate` and `--hosted` give the same):**

| keyring of the user | result |
|---|---|
| empty | step 4 fails: `gpg: no default secret key: No secret key`. `warnings: []`, `gaps: []` |
| has a key | step 4 **passes and signs with the key of the user**. Only the check in step 5, which few workflows have, fails |

With `mvn deploy -Prelease` (maven-gpg-plugin) the second row is a green release job whose files have the signature of a private person. (Maven itself was not run; step 4 is the command of the plugin.)

**Design:** ADR 0041 decides both facts: "A `gpg-private-key` is not imported (a note)" (#114). So this asks to change that decision. The ADR does not look at the second row: the step does not only lack a key, it takes another one, and the run says nothing. The note is in `result.shimmed[].notes` only; it is not in `warnings`, in `gaps` or in the hint of the failed step.

**Likely place:** `internal/shims/maven.go:66`, `javaMaven`: `res.Notes = append(res.Notes, "gpg-private-key is not imported")`.

**Possible fix:** import the key, into a `GNUPGHOME` of the leg and not into `~/.gnupg` (see `ls1`: the clean-up must not touch the keys of the user). Until then make it a gap (`unsupported:gpg-private-key`) with a warning.

"""+sh(pre('ls-min-javagpg')+'''export HOME="$PWD/../home"; mkdir -p "$HOME/.gnupg"; chmod 700 "$HOME/.gnupg"      # a private home
lci run --json --no-cache | jq -c '[.ok, .result.warnings, .result.gaps, (.result.failures[] | [.step, .tail[-1]])]'     # step 4: No secret key
gpg --batch -q --pinentry-mode loopback --passphrase '' --quick-gen-key "me <me@example.invalid>" ed25519 sign never    # the user has a key
lci run --json --no-cache | jq -c '[.ok, (.result.failures[] | .step)]'            # 5: step 4 signed with the key of the user
gpgconf --kill all
''')+V)
add('ls5','ls-min-repofields',
"`github.event.repository.html_url`, `clone_url`, `ssh_url` and the other addresses are empty in the push event, although lci knows server, owner and name: an SBOM or image label gets an empty source, `git ls-remote \"$clone_url\"` fails (false red)",
"""Minimal workflow (fixture `ls-min-repofields`):

"""+yml('ls-min-repofields')+f"""**Expected (GitHub):** {U}51579776211: green, with `html_url=https://github.com/sankalphs/lci-difftest`, `clone_url=https://github.com/sankalphs/lci-difftest.git`, `ssh_url=git@github.com:sankalphs/lci-difftest.git`.

**Actual (lci, default mode and --isolate):** the three values are empty and step 2 fails. `full_name`, `name` and `owner.login` are right. `warnings: []`, `gaps: []`. A step that only writes the value (`org.opencontainers.image.source=${{{{ github.event.repository.html_url }}}}`) is green with an empty label.

A comparison of the whole event (fixture `ls-event`, {U}51579938553) shows no other difference in the keys of a push: `commits`, `head_commit`, `compare`, `pusher` and the null fields are equal. `repository` has 4 keys in lci and 83 on GitHub.

**Design:** ADR 0085 fills `github.event.repository` from the API with `--hosted` and a token, and keeps lci offline without them. These addresses need no API: they follow from the server URL and `owner/name`, as `github.repositoryUrl` and `compare` do already. The same holds for `url`, `git_url`, `svn_url` and the `*_url` templates. Values that only GitHub knows (`id`, `visibility`, `topics`) are another issue (`ls3`).

**Likely place:** `internal/runner/event.go:155`, `basePayload`: `repo := map[string]any{{"full_name": ..., "default_branch": ...}}`.

"""+sh(pre('ls-min-repofields')+'''lci run --json --no-cache | jq -c '[.ok, .result.warnings, .result.gaps, .result.failures[0].step]'      # false, [], [], 2
grep -h '^DIFF::' .git/lci/runs/*/ci.yml/sbom/0/1.log
''')+V)
add('ls6','ls-min-tokenscan',
"(low) actions/checkout without a GITHUB_TOKEN secret: the token that GitHub leaves in `.git/config` is missing, and only a note in `result.shimmed` says so; `trufflehog filesystem .` fails on GitHub and is green in lci, no warning or gap (false green)",
"""Minimal workflow (fixture `ls-min-tokenscan`):

"""+yml('ls-min-tokenscan')+f"""**Expected (GitHub):** {U}51577331649: the leg `v5` fails, because checkout v5 wrote the job token into `.git/config` and the scanner finds it (detector `Github`). The leg with `persist-credentials: false` is green.

**Actual (lci):** both legs are green in the default mode and with `--isolate`. `warnings`, `gaps` and `missing_secrets` are empty. With `--isolate --secret GITHUB_TOKEN` (a random dummy value) the leg `v5` fails, as on GitHub. The default mode stays green with the token too.

The finding on GitHub is a real one: a step that uploads or packs the workspace takes the token along. lci hides it until the push.

**Design:** ADR 0082 and the README say that the extraheader is written only in an isolated leg and only with a given token, else a note. So the green result follows from the design. The request is to show it: list `GITHUB_TOKEN` in `missing_secrets`, or warn, when a job has a checkout before v6 (v6 keeps the token outside the workspace, #801) with `persist-credentials` on and a step that reads the whole folder (`trufflehog filesystem`, `gitleaks dir`, `tar`/`upload-artifact` of `.`). #1349 asks for something similar for `if: env.TOKEN != ''`.

**Likely place:** `internal/shims/fresh.go:498` (`res.Notes = append(...)`).

"""+sh(pre('ls-min-tokenscan')+'''lci run --json --no-cache | jq -c '[.ok, .result.warnings, .result.gaps, .result.missing_secrets]'              # true
lci run --json --no-cache --isolate | jq -c '[.ok, .result.warnings, .result.gaps, .result.missing_secrets]'    # true
export GITHUB_TOKEN="gh""s_$(head -c 200 /dev/urandom | base64 | tr -dc A-Za-z0-9 | head -c 36)"                 # a random dummy
lci run --json --no-cache --isolate --secret GITHUB_TOKEN | jq -c '[.ok, (.result.failures[] | [.job, .step])]'  # false, as GitHub
lci run --json --no-cache --secret GITHUB_TOKEN | jq -c '[.ok, .result.warnings]'                                # true
''')+V)
F={}
F['c1440']=f"""Secret scanners make this case worse: one finding keeps the gate red after the secret is gone.

Fixture `ls-min-scanlog`: `gitleaks dir . -v` with a rule of its own for a dummy key. GitHub: {U}51577339118 (green, the tree is clean).

1. A commit has a key. `lci run` is red, which is right. The scanner prints the key, so the key is now in `.git/lci/runs/<id>/.../3.log`, in `result.json` and in `.git/lci/last/<sha>.json`.
2. The user removes the commit, also from the reflog (`git gc --prune=now`). GitHub is green. lci stays **red**: `Fingerprint: .git/lci/runs/<id>/ci.yml/secrets/0/3.log:difftest:2` and more.
3. Each red run writes the key into new files again, so deleting the oldest logs does not end it. `--isolate` is green.

`trufflehog filesystem .` reads `.git/lci` as well, and reports the log of an **earlier step of the same run**. `gitleaks dir` with `--redact` or without `-v` does not print the key, so it does not start this. `detect-secrets scan --all-files` reads it too (tested by hand with a planted file in `.git/lci/runs`, not in a workflow); `detect-secrets scan` without the flag takes only tracked files. `syft dir:.` listed nothing from `.git/lci` here.

It also means that a leaked key stays in clear text in the logs after the user removed it from the history. The answer of lci could say so when a finding names a path below `.git/lci`.

"""+sh(pre('ls-min-scanlog')+'''lci run --json --no-cache | jq .ok                       # true
echo 'key = "DIFFTEST_''ABCDEFGH12345678"' > app.py && git -c user.name=t -c user.email=t@example.invalid commit -qam leak
lci run --json --no-cache | jq .ok                       # false, right
git reset -q --hard HEAD~1                               # the secret is gone
lci run --json --no-cache > ../o.json; jq -c '[.ok, (.result.failures[0].tail[] | select(startswith("Fingerprint")))]' ../o.json     # false
lci run --json --no-cache --isolate | jq .ok             # true
''')+C
F['c976']=f"""The other direction with a real tool: a branch that was never pushed makes a secret scan red.

Fixture `ls-min-wipleak`: `actions/checkout` with `fetch-depth: 0`, then `gitleaks git`, which reads `git log --all`. GitHub: {U}51577345855 (green). With a local branch `wip` that holds a dummy key and was never pushed, `lci run --isolate` is red for the clean branch, because `+refs/heads/*:refs/remotes/origin/*` brings `wip` into the workspace as `origin/wip`. `lci push` isolates by default, so the push of the clean branch is stopped until the user deletes or cleans an unrelated local branch.

In the default mode the result is the same (the README says that a job sees the full local history). A stash with the key was not found in either mode.

"""+sh(pre('ls-min-wipleak')+'''lci run --json --no-cache --isolate | jq .ok             # true
git switch -qc wip && echo 'LSWIP_''ABCDEFGH12345678' > note.txt && git add note.txt
git -c user.name=t -c user.email=t@example.invalid commit -qm wip && git switch -q fx/ls-min-wipleak
lci run --json --no-cache --isolate | jq .ok             # false: the branch wip was never pushed
lci run --json --no-cache | jq .ok                       # false
''')+C
F['c1101']=f"""The old pip also breaks a security gate: `pip-audit` without arguments checks the installed packages, and pip is one of them.

Fixture `ls-min-pipaudit` (`setup-python` with 3.12, `pip install pip-audit`, `pip-audit`): green on GitHub with pip 26.3.1 ({U}51577351449). In lci pip is 24.0, and the job is red with advisories that have nothing to do with the project:

```
pip  24.0    PYSEC-2026-1796 26.0
pip  24.0    PYSEC-2026-2875 26.1
...
```

The advice of the tool (upgrade pip) sends the user to a problem that GitHub does not have. With 3.11 it is the same (`ls-deps`, {U}51576605134: `pip` is in the list of lci only). With 3.13 both sides gave the same list here. Both sides ran in the same hour.

"""+sh(pre('ls-min-pipaudit')+'''lci run --json --no-cache | jq -c '[.ok, .result.warnings, .result.failures[0].tail[-4:]]'
''')+C
F['c1273']=f"""Two more tools, both security gates that the user's own settings switch off:

| tool | file of the user | GitHub ({U}51577357233) | default, `--isolate`, `--hosted` |
|---|---|---|---|
| hadolint | `~/.hadolint.yaml` with `ignored:` | failure | **success** |
| `npm audit`, `npm audit --audit-level=high` | `~/.npmrc` with `omit=dev` | failure (critical, in a dev dependency) | **success** |

`warnings` and `gaps` are empty. Fixture `ls-min-homegate`; with an empty home folder all three jobs fail, as on GitHub. The `.npmrc` row belongs to #1098 too.

"""+sh(pre('ls-min-homegate')+'''export HOME="$PWD/../home"; mkdir -p "$HOME"; unset NPM_CONFIG_USERCONFIG     # a private home
lci run --json --no-cache --isolate | jq -c '[.ok, .result.jobs[].status]'    # false, 3 x failure
printf 'ignored: [DL3003, DL3007, SC2164]\\n' > "$HOME/.hadolint.yaml"; echo 'omit=dev' > "$HOME/.npmrc"
for m in --isolate=false --isolate --hosted; do lci run --json --no-cache $m | jq -c '[.ok, .result.jobs[].status, .result.warnings, .result.gaps]'; done
''')+C
F['c1147']=f"""Secret scanners belong on the list as well: `gitleaks git` (and `trufflehog git file://.`) read the whole history.

Fixture `ls-min-shallowgate` (checkout without `fetch-depth: 0`, then `gitleaks git`). GitHub: {U}51580153435, `1 commits scanned`, green. This run pushed one commit; that a default checkout has one commit of a longer history is shown by the run in the issue.

When an older commit had a key that a later commit removed, the default mode of lci is **red** and `warnings` is empty, while `--isolate` is green. The more important side is the hint that is missing: the gate on GitHub looks at one commit only, so it does not do what the user thinks, and a local run that scans everything hides this. `fetch-depth: 0` is the fix for both. `commitlint --from` and `gitlint --commits` have a range in their arguments and are the same case.

"""+sh(pre('ls-min-shallowgate')+'''git config user.name t; git config user.email t@example.invalid
echo 'k = "DIFFTEST_''ABCDEFGH12345678"' > a.py && git commit -qam "add a key"
echo b > a.py && git commit -qam "remove the key"
for m in --isolate=false --isolate; do lci run --json --no-cache $m | jq -c '[.ok, .result.warnings]'; done    # false [], true []
''')+C
F['c1074']=f"""A signing step leaves the repository in a state in which the user cannot commit.

Fixture `ls-min-signconfig`: `crazy-max/ghaction-import-gpg@v6` with `git_user_signingkey: true` and `git_commit_gpgsign: true` (`.lci.yml` has `remote_actions: true`), then a second job that makes a commit. GitHub: {U}51579450704, both jobs green.

In the default mode the action writes `user.name`, `user.email`, `user.signingkey`, `commit.gpgsign=true` and `push.gpgsign` into `.git/config` of the user, and its post step deletes the key. Then:

- the second job fails in the same run: `gpg: signing failed: No secret key` (false red);
- after the run each `git commit` of the user fails with `fatal: failed to write commit object`. The message names a key id that the user has never seen, and nothing points to lci or to the workflow.

main and 5b2d0a9 say nothing about it. The branch batch/13 (8d724e65) names the three new config sections with the undo commands, which is the right help here; the second job is red there too. `--isolate` is green in both runs and changes nothing.

"""+sh(pre('ls-min-signconfig')+'''export HOME="$PWD/../home"; mkdir -p "$HOME/.gnupg"; chmod 700 "$HOME/.gnupg"      # a private home
git config --global user.name me; git config --global user.email me@example.invalid
git config --local --name-only --list > ../before
for m in --isolate=false --isolate --isolate; do lci run --json --no-cache $m | jq -c '[.ok, (.result.failures[]? | [.job, .step, .tail[-1]])]'; done     # false, true, true
git config --local --name-only --list | diff ../before -        # what stays in the repository
git commit --allow-empty -m "my own work"; echo "exit $?"       # 128
''')+"Linux only (Ubuntu 24.04), lci main e0abca6 and 5b2d0a9; batch/13 as written above.\n"
if __name__=='__main__':
    t=json.load(open(f'{H}/../out/ls-min-taskgate/gh.json'))['runs'][0]['url'].split('/')[-1]
    for x in I: x['body']=x['body'].replace('@TASK@',t)
    json.dump(I,open(H+'/issues-ls.json','w'),indent=1,ensure_ascii=False)
    for k,v in F.items(): open(f'{H}/ls_{k}.md','w').write(v)
    print([(x['key'],len(x['title']),len(x['body'])) for x in I],list(F))
