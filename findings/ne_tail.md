## Comments for existing issues

- `ne_c966.md`: slot times and a committed generated file (false green on the first run after a source change), fixture `ne-min-slotgen`.
- `ne_c187.md`: (low) new branch, `github.event.commits` and a moved `origin/main`; cached against uncached only.
- `ne_c220.md`: a file changed and put back during a shared run; also for `lci watch`.

## What was tested

| Area | How much | Result |
|---|---|---|
| `lci watch` against a fresh `lci run --no-cache` | about 45 cases: rename save, backup save, same size and mtime, delete, new folders at once, names with a line break and non-ASCII, mode, symlink, `.gitignore`, `.gitattributes`, `.lci.yml`, broken and repaired workflow, local action, amend, reset, switch, linked worktree, symlinked root, started in a subfolder, path of 1200 characters, burst of 6000 files, folder renames, un-ignored folder, `--isolate`, `--job`, `--poll` | match, except ne5, ne6, ne7 |
| watch and signals | SIGINT, SIGTERM, SIGHUP, shared and `--isolate` | SIGINT and SIGTERM: exit 130 after 5 s, no process left; SIGHUP leaves the step process (lci has no SIGHUP handling: same cause as nc6) |
| watch options | `--max-runs`, bad `--job`, `--workflow`, `--event`, `--interval` | exit codes as documented |
| edit histories (`findings/ne_seq.py`: 20 random steps of about 60 kinds, cached against `--no-cache`, with a shrinker) | default cache 163 steps, `task_cache` 160, `task_cache` + `duplicate-legs` 160, `--isolate` 140, `--isolate` + `task_cache` 120 | match, except `ne_c187.md` |
| slot against `LCI_SLOTS=0` with the same histories, also dirty trees | 160 steps | match; a repository made again at the same path gives pv3 |
| `lci init --triggers` (`findings/ne_initfuzz.py`: random `on:` forms, comments, CRLF, mixed line ends, BOM; the patch is applied with `git apply` and compared as YAML) | 960 workflow files | the workflows keep their meaning, except ne8 |
| `lci init` (guide) | AGENTS.md as a symlink to CLAUDE.md, mode 600, open code fence, CRLF, no line end, second run | text of the user kept, second run `unchanged` |
| `lci hook` | plain, own hook with `--chain`, husky 9.1.7, `core.hooksPath` in and outside the repository, linked worktree, uninstall | ne1, ne2, ne3; uninstall puts the old hook back |
| watchers in steps (`ne-watchers`): `node --watch`, inotify through ctypes, `fs.watch` recursive, inotify on the command files, `make -q` after checkout, live reload server over two steps | shared run and 4 `--isolate` runs | match on the first run; from the second `--isolate` run on, `ne_c966.md` |

## Not filed

- `lci init --triggers` on a file with mixed line ends makes all of them CRLF, so the diff shows each line (the meaning stays).
- `lci init --triggers` stops with `patched workflow: yaml: ...` for all files when one push filter has a flow list whose items are less indented than the key (`branches: [` and then ` main` at column 1). It writes nothing.
- Watch loses the events of a folder that replaced an empty folder by a rename (`mv -T new old`) until the next full scan (30 s or more).
- An edit of the same file during two runs in a row is not seen: documented in ADR 0118. In JSON mode no event tells it.
- Uncommitted edits inside a submodule do not start a run (GitHub does not see them either).
- Empty folders and `core.autocrlf` with `task_cache` change a run but not the cache key: documented limits (ADR 0037, ADR 0103).

## Fixtures

| fixture | GitHub run | linux |
|---|---|---|
| ne-watchers | https://github.com/sankalphs/lci-difftest/actions/runs/51385474277 | MATCH (first run; the finding needs the repro steps) |
| ne-min-hookpush | https://github.com/sankalphs/lci-difftest/actions/runs/51389619540 | MATCH (first run; the finding needs the repro steps) |
| ne-min-husky | https://github.com/sankalphs/lci-difftest/actions/runs/51387001736 | MATCH (first run; the finding needs the repro steps) |
| ne-min-indexlock | https://github.com/sankalphs/lci-difftest/actions/runs/51387009831 | MATCH (first run; the finding needs the repro steps) |
| ne-min-watchloop | https://github.com/sankalphs/lci-difftest/actions/runs/51385485860 | MATCH (first run; the finding needs the repro steps) |
| ne-min-watchmode | https://github.com/sankalphs/lci-difftest/actions/runs/51385497713 | MATCH (first run; the finding needs the repro steps) |
| ne-min-watchinputs | https://github.com/sankalphs/lci-difftest/actions/runs/51387020834 | MATCH (first run; the finding needs the repro steps) |
| ne-min-tagrelease | https://github.com/sankalphs/lci-difftest/actions/runs/51385519653 | MATCH (first run; the finding needs the repro steps) |
| ne-min-slotgen | https://github.com/sankalphs/lci-difftest/actions/runs/51386991638 | MATCH (first run; the finding needs the repro steps) |

Obsolete branch to delete from another host: `fx/ne-min-hookref` (its test passed by mistake: "broken" contains "ok"; replaced by `ne-min-hookpush`).
