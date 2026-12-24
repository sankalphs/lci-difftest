# LS: security and quality gates

lci main e0abca6 on one Linux host (Ubuntu 24.04, as root), 2026-12-24; each repro block also with 5b2d0a9 and the branch
batch/13 (8d724e65). Driver: `ls_drv.py` (runs a fixture per build and mode, compares the `DIFF::` values with GitHub).
`ls_mk.py` writes `issues-ls.json` and `ls_c*.md`; `ls_repro.py` runs their repro blocks as written. Secrets are dummies
with a rule of our own; keys are made in the step.

## Issues (`issues-ls.json`)

| key | short | fixture | GitHub |
|---|---|---|---|
| ls1 | steps use the real `~/.gnupg`: a clean-up deletes the only secret key of the user; false green `gpg --verify`; false red release check | ls-min-importgpg, ls-min-gpghome | runs/51578756618 (green), runs/51577317610 (`verify` red, `release` green) |
| ls2 | `task_cache` reuses a pass for `commitlint --last` and `npm audit` | ls-min-taskgate | runs/51577487505 (`message` red, `audit` green) |
| ls3 | `if:` on the visibility of the repository: the scan is skipped, no warning or gap | ls-min-visibility | runs/51578988984 (`scan`, `scan-step` red) |
| ls4 | (enhancement; ADR 0041 decides the note) setup-java `gpg-private-key` not imported: signs with the key of the user | ls-min-javagpg | runs/51577791884 (green) |
| ls5 | `github.event.repository.html_url`, `clone_url`, `ssh_url` empty | ls-min-repofields, ls-event | runs/51579776211, 51579938553 (green) |
| ls6 | (low; follows from ADR 0082) no token in `.git/config`, the scan of the folder is green | ls-min-tokenscan | runs/51577331649 (`v5` red) |

Comments: `ls_c1440.md` (ls-min-scanlog, runs/51577339118), `ls_c976.md` (ls-min-wipleak, runs/51577345855),
`ls_c1101.md` (ls-min-pipaudit, runs/51577351449), `ls_c1273.md` (ls-min-homegate, runs/51577357233), `ls_c1147.md`
(ls-min-shallowgate, runs/51580153435; `lr_c1147.md` is for the same issue, join them), `ls_c1074.md` (ls-min-signconfig,
runs/51579450704).

None is "(main only)". The only difference between the builds: batch/13 warns about the new sections of `.git/config` (`ls_c1074.md`).

## Table: tool x scenario

"=" is equal to GitHub. "-" was not run.

| tool | clean clone | files of the user in the tree or `.git` | history, branches | settings in `~` |
|---|---|---|---|---|
| gitleaks 8.28 `dir` | = | reads `.git/lci` (c1440) | - | - |
| gitleaks `git` | = | = | local branch (c976), older commits without a warning (c1147) | - |
| trufflehog 3.90.5 `filesystem` | no job token (ls6) | reads `.git/lci` (c1440) | - | - |
| trufflehog `git` | = | - | - | - |
| detect-secrets 1.5 | hook with baseline = | `--all-files` reads `.git/lci` (by hand) | - | - |
| semgrep, bandit, reuse, zizmor, actionlint | = | - | - | - |
| hadolint 2.12 | = | - | - | `~/.hadolint.yaml` (c1273) |
| npm audit | = | - | reused by the task cache (ls2) | `~/.npmrc` `omit=dev` (c1273) |
| pip-audit | old pip (c1101) | - | - | - |
| pnpm audit, secretlint, codespell, pre-commit (local hooks) | = | - | - | - |
| commitlint, DCO check over the push range | = | - | reused by the task cache (ls2) | - |
| license-checker, pip-licenses, go-licenses, npm sbom | = | - | - | - |
| syft 1.30 | = with `--isolate` | lists `node_modules` in the default mode (README) | - | - |
| gpg sign and verify, `git verify-commit`, `verify-tag` | = with an empty keyring | - | - | `~/.gnupg` (ls1) |
| ghaction-import-gpg (`remote_actions`) | = | writes `.git/config` (c1074) | - | deletes the key (ls1) |
| setup-java `gpg-private-key` | not imported (ls4) | - | - | signs with the key of the user (ls4) |
| minisign, `sha256sum -c`, file modes, reproducible tar, `git archive`, SOURCE_DATE_EPOCH | = | - | - | - |

## Matched

- SARIF and report files of gitleaks, exit codes, the problem matcher of actionlint and the annotations of zizmor.
- Skipped security actions are gaps by name, the status is not ready: gitleaks-action, codeql init/analyze/upload-sarif,
  scorecard, attest, attest-build-provenance, import-gpg without `remote_actions`. The id-token warning is given.
- `--failed` at a new commit that adds a secret: green run, but `lci status` says `guard.partial_run`.
- No gpg-agent of a run was left. `GNUPGHOME` in the workspace, in RUNNER_TEMP and in `--hosted` works.
- With `--isolate`, of about 23 global git settings only the known `protocol.*`, `commit.gpgsign` and `tag.gpgSign` change results (#1079).
- A stash with a secret is not found by `gitleaks git`.

## Differences that are no finding

- ls-docker (runs/51577931262): `uses: docker://` with `gitleaks git` finds the leak in lci and not on GitHub (there "dubious
  ownership"; lci ran as root here, class of #1299). `container.options: --entrypoint=` breaks the job container (#1001).
- Agent sockets fail in a long TMPDIR (#1211).
- cargo-deny: exit code 1 in lci, 4 on GitHub; the private RUSTUP_HOME here had no Rust toolchain. Not studied.
- 5b2d0a9 and main at the same time with one `LCI_ACTIONS_DIR`: the marker files differ, so each build fetches the action again and
  replaces the folder that the other one uses (`copy the action for the job: ... no such file`, or `MODULE_NOT_FOUND`). Two runs of
  one build, and main with batch/13, had no such error (also with an empty cache). Only with an old version, so no issue.

## Not verified

ssh signing and `gpg.ssh.allowedSignersFile` (no ssh-keygen here); cosign, trivy, osv-scanner (downloads or API refused);
`npm audit signatures` (host refused); checkov, yarn audit, signify; real runs of upload-sarif, attest, dependency-review and
scorecard; `--hosted` with a token (identity fields); lci as a normal user; a new advisory between two runs (only reasoned from the
cache hit); a leg cache run after a changed ignore file; Maven itself for ls4; a private repository for ls3.

## Filing (orchestrator)
- #1460-#1465 (ls1 #1460, ls3 #1461, ls2 #1462, ls4 #1463, ls5 #1464, ls6 #1465). Comments #976, #1074, #1101, #1147, #1273, #1440. All blocks repeated on three builds.
