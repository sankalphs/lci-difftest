# AG: tools that no round had tried (hooks, signing, scanners, JVM builds)

lci main 0816af9d on one Linux host (Ubuntu 24.04, as root), 2026-12-24; each repro block also with e0abca6 and 5b2d0a9.
`ag_drv.py` runs a fixture in a new clone per mode and compares the `DIFF::` lines with GitHub; `ag_repro.py` runs the repro
blocks as written. All keys were made for the test and thrown away. `RUN<id>` = https://github.com/sankalphs/lci-difftest/actions/runs/<id>

## Issues (`issues-ag.json`)

| key | short | fixture | GitHub |
|---|---|---|---|
| ag1 | `pre-commit run` hides the unstaged edits of the user in the shared tree: gone after a stop, a timeout or a save during the run (data loss); false green with `--parallel 2` | ag-min-stash-a, ag-min-stash-b | RUN51639479619 (green), RUN51639488313 (`test` red) |
| ag2 | `GPG_TTY`: the passphrase prompt of a job opens on the terminal of the user (false green, or a hang) | ag-min-gpgtty | RUN51639042965 (red) |
| ag3 | `DIRENV_DIFF`: `direnv exec` in a step undoes setup-node and the job `env:` (false green) | ag-min-direnvnode, ag-min-direnv | RUN51639349487, RUN51639029854 (leg 20 red) |

Comments: `ag_c1164.md` (age key of sops, minisign key), `ag_c1079.md` (git alias, `allowedSignersFile`, `includeIf` with `--hosted`),
`ag_c1192.md` (environments of pre-commit), `ag_c1273.md` (`~/.lein/profiles.clj`), `ag_c1358.md` (`SKIP`, `LEFTHOOK=0`, kept by the leg cache),
`ag_c1085.md` (`lefthook run` moves the pre-push hook of lci). None is "(main only)".

## Table: tool x scenario

"=" is equal to GitHub. The clean runs are fixture ag-tools, RUN51638171794, with `--isolate` and with `--hosted` (one difference, in the row of direnv).

| tool | clean home | with something of the user | verdict |
|---|---|---|---|
| pre-commit 4.0.1, commitizen 4.8.3 | = (exit codes, `SKIP`, `install`, hook on commit) | unstaged edits (default mode) | **ag1** |
| | | `SKIP` exported | false green, c1358, RUN51639036939 |
| | | environment of an earlier run | false green, c1192, RUN51640070317 |
| lefthook 2.0.4 | = | partly staged file, stopped | edit gone, a stash entry has it (in ag1; by hand, 2.3.3) |
| | | hooks in `.git/hooks` (default mode) | moved, c1085 |
| | | `LEFTHOOK=0` exported | false green, c1358, RUN51639036939 |
| lint-staged 16.2.6 | = | partly staged file, stopped (by hand, 17.7.1) | edit gone, the undo command of lci works (in ag1) |
| husky 9.1.7, commitlint 20.1.0 (`--edit`, range, `--last`) | = | - | |
| direnv 2.35.0 | = (blocked, `allow`, `export gha`) | direnv loaded in the shell | **ag3** |
| | | `direnv allow` of an earlier run or job | from the second `--hosted` run on, a job without `allow` passes (`blocked=0` in ag-tools, GitHub 1): the path of the workspace is the same each time; class #1190, no comment written |
| | | `.envrc` allowed (default mode) | `direnv exec` without `allow` passes (by hand, class #1273) |
| git-cliff 2.7.0 | = | - | |
| git with SSH signatures (commit, tag, verify, unknown key) | = | `allowedSignersFile` | false green, c1079, RUN51639131676 |
| git aliases, `includeIf` | = | `alias.*`, `gitdir:~/work/` | false green, false red with `--hosted`, c1079, RUN51640551013 |
| gpg with a passphrase | = | `GPG_TTY` | **ag2** |
| minisign 0.11 | = | secret key in `~/.minisign` | replaced by `-G -f`, c1164 (by hand) |
| cosign 2.4.1, local keys, `sign-blob`, `verify-blob` | = | second run in the default mode | `generate-key-pair` finds `cosign.key` of the first run and stops: shared tree, ADR 0030 |
| sops 3.9.4, age 1.2.1 | = | `~/.config/sops/age/keys.txt` | false green and loss of the key, c1164, RUN51639131676 |
| gitleaks 8.28 (SARIF), semgrep 1.99 (local rules, SARIF), detect-secrets 1.5 | = | - | |
| osv-scanner 1.9.2 `--offline`, grype 0.87 without a database | = (both fail) | - | |
| Leiningen 2.11.2, offline | = | `~/.lein/profiles.clj` | false green, c1273, RUN51639244860 |
| setup-java v3, v4, v5 `cache: sbt` (key, only `project/Build.scala`) | =, RUN51639356480 | - | |
| sbt/setup-sbt@v1 with `remote_actions` | stops at its signature check | - | environment: the proxy refuses the sigstore host |

## Matched
- With `--isolate`, the hooks that a job installs (lefthook, pre-commit, husky) are not in the next job that uses the slot (`scrubClone`, read in the code).
- `lci watch` does not loop when pre-commit takes edits away and puts them back.
- No process of these tools was left after a run.

## Differences that are no finding
- ag-tools in the default mode: jobs after `git commit` in an earlier job stop at the checkout ("not the tested commit"), ADR 0204.
- ag-tools through the harness (clone with all branches): `fetch-depth: 0` fails on a branch name with a U+00A0 blank, known (mh.md). Use a single-branch clone.
- setup-sbt with `JAVA_TOOL_OPTIONS` set: its cache key holds the output of `java -version`, so a comma in the variable is a key error. ADR 0032, the variable is of this machine.
- `npx <tool>` without a version is not old: npm 10 asks the registry again.

## Not verified
- sbt (server, `sbt --client`, `~/.sbt`, `~/.ivy2`, the disk cache of sbt 2), Mill, Clojure CLI, scala-cli and Bloop, Coursier: Maven Central
  answered this machine with 404 and `retry-after: 55000` for most files, clojars and repo.scala-sbt.org are refused. No other source was tried.
- Which processes a JVM build leaves; lci `--actions-cache persist` with `~/.sbt`.
- trivy (the release was not found), syft (done by LS), cosign with a registry or Rekor, Earthly and Dagger (containers have no internet here), Lerna-Lite.
- `git lfs` hooks; lci as a normal user; pinentry with a window (gnome, mac).

## Branches
Obsolete: fx/ag-min-hidden (first form of ag1). Keep the others.

## Filing (orchestrator)
- #1523-#1525 (ag1 #1523, ag2 #1524, ag3 #1525). Comments #1079, #1085, #1164, #1192, #1273, #1358. All blocks repeated on 0816af9d, 5b2d0a9 and e0abca6.
