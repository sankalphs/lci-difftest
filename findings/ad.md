# AD: decisions (ADRs) of lci that no round tested

- lci main 0816af9d; e0abca6 and 5b2d0a9 for the age of a difference. Linux (Ubuntu 24.04). 2026-12-24.
- Runs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`. Fixtures: `ad-*`. Issues: `issues-ad.json` (ad1 to ad11), comments: `ad_c553.md`, `ad_c906.md`, `ad_c1256.md`, `ad_c1313.md`.
- Verdicts: **holds**; **ADR wrong** (GitHub differs from what the ADR says or assumes); **lci differs** (lci does not do what the ADR says); **measured** (the ADR said "not measured", here is the answer); **docs**; **not testable**.

## Claims

| ADR | Claim | Verdict | Run / check |
|---|---|---|---|
| 0201 | Server fields evaluate all arguments; a failing field fails the job | holds for the other job fields; **lci differs** for a job `name:` (ad1) | 51630734610, 51630006630, 51629297176 |
| 0201 | Which message wins when two arguments fail: not measured | not testable: GitHub fails each such job, but the API has no message for a job that is not created. The 12 forms fail on both sides, the same forms in a job `if:` are equal too | 51632680449 (`ad-msgs`) |
| 0203 | A call that fails follows the rules of one that passes: not measured | measured: the expression rules hold, also for a cancelled call; but one failing output drops all outputs, as in a call that passes: **lci differs** (ad2) | 51630741421, 51629290889 |
| 0210 | `{a-b:1}` and other unquoted names: not measured | measured, **lci differs** (ad5) | 51630747976, 51629276340, 51629991313 |
| 0210 | Raw control characters other than U+0001, U+001B, tab, LF: not measured | measured, holds (CR passes, the others fail) | 51629276340 |
| 0210 | Texts after the value, comments, numbers, escapes | holds, 58 texts; block comments are #925 | 51629283594 |
| 0147 | `action.yml` scalars: hex, octal, signs, floats, overflow, U+FFFD, BOM | holds | 51629795488 |
| 0147 / #513 | The runner refuses every YAML tag in `action.yml` | **ADR wrong** (the #513 text; 0147 itself has the right rule): core tags work (ad4) | 51630754141, 51631164461 |
| 0147 | A called workflow in Windows-1252 fails the caller | holds; a UTF-32 callee must fail too: **lci differs** (comment #553) | 51629825187, 51629825734, 51629825822 |
| 0131 | The lock on the tool cache "costs time, not correctness" | **ADR wrong** (ad3) | 51630760598, 51629808584 |
| 0213 | Files that are removed during a save: "GitHub may save nothing" | measured: GitHub saves nothing, also when a file grows: **lci differs** (ad6) | 51630767760, 51629801964 |
| 0213 (next to it) | Kinds of files in an entry: fifo, dangling link, sparse, hard links, 250 byte names, odd names, modes, times | holds, 12 of 13; a socket file is not in GitHub's entry, and in default mode it is still in the shared tree. By hand with `--isolate` a fifo is not restored (GitHub restores it): very low, no issue | 51631747935 (`ad-cachekind`) |
| 0166 | A held file fails the step; a shared lock and an open handle do not | holds | 51629788386 |
| 0166 | The .NET texts of other read errors: not known | measured (ad7, table) | 51629788386 |
| 0166 | The same rules for all command files | **ADR wrong** for `GITHUB_PATH` (ad7) | 51630774180 |
| 0116 | The versions that a shim supports are not tracked | measured: tags with `set-env`/`add-path` cannot work on GitHub (ad8); the next tags work and give the asked version | 51631179853, 51630781270, 51633283047, 51633450695 |
| 0207 | Matcher files per tag; rows of setup-go, setup-java, setup-dotnet v1.0.0, setup-rust-toolchain v1.4.3 and v2 not compared | measured: right for go, java, node, dotnet, rust v1.10.1 and later. rust v1.0.0 to before v1.6.0: the shim adds none (#906, comment) | 51629815857, 51632687597 |
| 0096 | cgroup limit minus usage is the free memory | **ADR wrong**: the page cache counts as used (ad10) | by hand, `ad-min-memgate2` (GitHub 51632014156) |
| 0096 | Flag, `.lci.yml` key, limits, events, `timeout-minutes` and fail-fast while a leg waits | holds | by hand |
| 0144, 0211 | Home files are put back as they were, also after a kill | **lci differs** for a linked file (ad9); holds for kill, SIGHUP, delete, an edit of the user after the kill (`home/kept`) | 51631602362, by hand |
| 0133 | Replay of `create` for a push that makes a branch; payload; `branches:` ignored | holds; `types:` **lci differs** (ad11). `sender` is missing in the payload without `--hosted` | 51629312811, 51629311222 |
| 0167 | `ghs_` token: characters after the dot not tested | measured (comment #1256) | 51631172539, 51631593630 |
| 0198 | A logged command is masked by its unescaped text; the other escapes stay | holds, 16 forms on stdout and stderr. GitHub shows an annotation `title` unmasked, lci masks it (safer, no issue) | 51631741436 (`ad-cmdmask`) |
| 0177 | Linux lookup of the shell and programs | holds, 17 of 18; a link loop with the name of the program: GitHub stops, lci takes the next one (very low) | 51630614216 |
| 0184 | `env:` keys: OrdinalIgnoreCase repeats | holds, 21 pairs in all levels, `with:` and outputs | 51630965842 |
| 0205 | `toJSON` of secrets and of U+0085 | holds, 13 forms | 51630630795 |
| 0208 | A reused slot gives each tracked file and folder a new time in index order | holds: three runs in one slot with edits, a deleted file and old times; also with `path:`, sparse checkout, `fetch-depth: 0` and `--hosted` | 51632673311 (`ad-mtime`) |
| 0197 | Steps have no git variable that selects a repository | holds: alias, `-c`, subfolder, linked worktree, `rebase -x`, pre-commit; the repository of the user is unchanged. `GIT_AUTHOR_*` stay as stated; `GIT_AUTHOR_DATE`, `GIT_EDITOR=:`, `GIT_SEQUENCE_EDITOR`, `GIT_CHERRY_PICK_HELP` stay too, which the ADR does not say (docs, low) | by hand |
| 0015 to 0019, 0053 | CLI contract | holds, 42 forms of arguments (exit code, `error.code`, hint) | by hand |
| 0063, 0070 | No job ran: warning and `guard.no_jobs` | holds | by hand |
| 0089 | bun in place of node tools | holds, 22 forms | by hand |
| 0092 | `init --triggers`: guard, patch, undo | holds; `triggers.undo` is prose with a command in it ("before the commit; after it: ..."), and its path is right only at the root (docs, low) | by hand |
| 0044 | `doctor` and `run` match the versions of setup-* steps in the same way | holds, 18 forms (node, go, python, java; ranges, files, `lts/*`, matrix) with `toolchains: local` | by hand |
| 0045 | `plan` lists the shimmed and skipped steps that `run` then has | holds, with the stated exceptions (checkout `ref:`, another run id, the inner steps of a local action, an `if:` that is not known at plan time) | by hand |
| 0052 | `init --triggers` edits each form of `on:` and keeps the rest of the file | holds, 23 forms: the patch applies, the file loads, a second run finds nothing; a flow mapping and an anchor get a `note` | by hand |
| 0107 | Parity: `accept_skips`, `next`, exit 4 | holds, 13 cases | by hand |
| 0068 | State and results | holds | by hand |
| 0165 | A nested composite action and its posts: not tested on GitHub | measured before by MG (51472837741) | - |
| 0173 | An expression in `cache-mode` is refused: not tested | measured before by PE, PS and NK | - |
| 0179, 0212, 0214 to 0218 | - | covered by #766, #767, #768, #1227 and by AA | - |
| 0101, 0199, 0051 | `lci watch`, the hook | covered by filed issues; read only, not run again | - |

## Not tested here

- 0110 (tag pushes: no tags allowed in this round), 0005 and 0046 to 0050 (post, push, status: not allowed), 0145, 0150, 0174 (Windows), 0180 (rename limit), 0173 the default for low-trust triggers, 0200 and 0202 (own token in a `run:` step; read only), 0190, 0209, 0028, 0038, 0057 (read, no new claim about GitHub found; not run).
- Internal or process: 0001 0004 0011 0012 0014 0020 0029 0055 0059 0060 0061 0066 0067 0074 0075 0098 0120. Replaced: 0012 by 0020, 0013 by 0062, 0020 in part by 0074, 0185 in part by 0189.
- 0213: a file whose time only changes, a new file, a truncated file, a file removed late. The fixture for it (`ad-csave2`) was refused by a permission check before it was published, and was dropped.
- cgroup v2 for ad10: read in the code, not run.

## Docs

- README, `docs/agents.md`, `docs/cli-contract.md`, `lci help` and the text of `lci init` do not contradict the ADRs of this list on the points read.
- `docs/agents.md` recommends `--memory-headroom` for a host with 16 GB or less; see ad10 for containers.
- No user document says that two actions with `@actions/tool-cache` wait for each other (ADR 0131, ad3), or that a cache save goes on while files change (ADR 0213, ad6). Only the step log has the first one.

## Branches

- Minimal: `ad-min-jobname`, `ad-min-callout`, `ad-min-toollock`, `ad-min-acttag`, `ad-min-jsonname`, `ad-min-cachegrow`, `ad-min-pathfile`, `ad-min-oldtag`, `ad-min-homelink`, `ad-min-memgate2`, `ad-create2`.
- Probes: `ad-json1` to `ad-json3`, `ad-callout`, `ad-srvmisc`, `ad-create1`, `ad-held`, `ad-read`, `ad-enc`, `ad-csave`, `ad-bglock`, `ad-mtags`, `ad-mtags2`, `ad-neg0`, `ad-names`, `ad-tag3`, `ad-lookup`, `ad-keys2`, `ad-keys3`, `ad-secjson`, `ad-oldtags`, `ad-oldtags2`, `ad-olddotnet` (GitHub only), `ad-mask`, `ad-mask2`, `ad-cmdmask`, `ad-cachekind`, `ad-msgs`, `ad-mtime`.
- Obsolete, my errors: `ad-tag`, `ad-tag2`, `ad-keys`, `ad-min-memgate` (its cache fill depends on what the host has in memory).

## Filing (orchestrator)
- #1503-#1513 (ad1 #1503, ad2 #1504, ad3 #1505, ad4 #1506, ad5 #1507, ad6 #1508, ad7 #1509, ad8 #1510, ad9 #1511, ad10 #1512, ad11 #1513). Comments #553, #906, #1256, #1313. All blocks repeated on 0816af9d, e0abca6 and 5b2d0a9; the comment fixtures on 0816af9d.
