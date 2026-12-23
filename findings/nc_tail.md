## Comment candidates

- `nc_c209.md` for #209: secret GPG keys of a job stay in `~/.gnupg`.
- `nc_c1038.md` for #1038: `core.splitIndex = true` in the global config of the user shows it too, with no git command in the steps.

## Fixtures

| fixture | GitHub run | lci | result |
|---|---|---|---|
| nc-release | 51282013733 | --isolate | `has_commit` (nc5); version bump, changelog, annotated tag, `--follow-tags`, refused non-fast-forward push, lease, bundle, archive match |
| nc-pages | 51282056584 | --isolate | nc7; no host identity: known (`gitwarn.go`) |
| nc-backport | 51282026516 | --isolate | `rebasing2` (nc7); cherry-pick with conflict, `merge-tree`, rebase, `bisect run` match |
| nc-patch | 51282038304 | --isolate | MATCH (format-patch, am, subtree, stash, notes, sparse checkout, maintenance, gc, repack, clones, hooks, trailers, index.lock) |
| nc-regen | 51282050301 | --isolate | nc8; "commit back", `hashFiles` before and after, push with `permissions: contents: read` to a local remote match |
| nc-sign | 51282063684 | --isolate | `gpg-after` (comment for #209); GPG in `RUNNER_TEMP`, loopback pinentry, wrong passphrase, no tty, openssl CA and signatures, provenance file, checksums match |
| nc-ssh | 51377975305 | default | MATCH (container `alpine/git`: ssh-keygen modes, ssh-agent over steps, signed commit and tag, `allowed_signers`) |
| nc-ident | 51282069590 | --isolate | only the identity of the host (README, ADR 0175) |
| nc-min-temprepo | 51282076232 | default, from a worktree hook | nc1 |
| nc-min-hookenv | 51282082799 | --isolate, from a hook | nc2, comment for #1038 |
| nc-min-pushrec | 51282097710 | default, hook installed | nc3 |
| nc-min-release | 51282089835 | default | nc4 |
| nc-min-lostcommit | 51376624445 | --isolate | nc5 (main only) |
| nc-min-globalcfg | 51378808900 | default, killed | nc6 |
| nc-min-usedbranch | 51377889984 (first form: 51376617088) | --isolate | nc7 |
| nc-min-localsha | 51376633507 | --isolate | nc8 |
| nc-min-hostcfg | 51378358245 | --isolate with one global key | nc9 |

The harness itself shows MATCH for nc-min-temprepo, -hookenv, -pushrec, -release and -hostcfg: their difference needs the start conditions of the repro commands.

## Checked and matching

- The repository of the user before and after `--isolate` (refs, HEAD, config, reflogs, hooks, stash, file modes, objects), with a clean tree and with staged, intent-to-add, untracked and stashed changes, depth 1 and 0, after success, failure, SIGINT, SIGTERM, SIGKILL and SIGKILL at a random moment (32 runs): only the stat data in `.git/index` changes, and a dirty tree adds a few loose objects (ADR 0121).
- 164 global git config values against the checkout of `--isolate`, first and second run (see nc9).
- Leg cache: a new or deleted tag gives a miss for a job that runs `git tag` or `git describe`.

## Ruled out

- The user's global git config and identity are visible to steps: ADR 0139, ADR 0175 (nc9 is a request).
- In the default mode a commit makes the next `actions/checkout` fail: ADR 0040.
- `job.global` of nc-ident: a `git config --global` of an earlier job is seen: ADR 0175.
- `checkout ... fatal: bad object HEAD` after the test repository was made again at the same path: #1030.

## Not verified

- SSH on the host: the test machine has no `ssh`, `ssh-keygen` or `ssh-agent`; only in a container.
- `lci push` (not allowed in this round), macOS, Windows, `--hosted`.
- `gpg.format=ssh` or a signing key in the config of the user that works without a prompt: a bot commit would get the signature of the user (from the design, not run).
- `git maintenance start` and `git config --system`: they write crontab and `/etc` of the test machine.

## Auxiliary refs to delete

`fx/nc-release-base`, `fx/nc-backport-base`, `fx/nc-patch-base` and `fx/nc-regen-base` (made by `pp_pub.py`). No tag was pushed.
