# TD findings: push event payload and run identity

lci: Windows `lci 0.0.0-dev+5b2d0a9`, WSL same commit 5b2d0a9. All three findings are also on main 4e2d132b
(same code: `internal/git/git.go` `TrimRight(..., "\r\n")`, no length cap; `internal/runner/leg.go:410` `MarshalIndent`).
Driver: `python findings/td_tool.py run <fixture>` (fixtures built from raw commit objects with the dummy
identity `fx <fx@example.invalid>`, private LCI_STATE_DIR/LCI_ACTIONS_DIR, `--parallel 1`, `--os-policy strict
--no-cache` from harness/local.py; `ffmix` plan: lci sees origin/<branch> = the old tip through U_BEFORE).
Dump script: `fixtures/td-pay1/.github/td_dump.py` (prints types, shapes and own commit data; but see Notes: its
`E_EVENT` env made GitHub log the whole payload).

## 1. (low) Push payload commit messages keep trailing spaces and tabs; GitHub trims all trailing whitespace from `commits[].message` and `head_commit.message`

- OS: both. Severity: low (scripts that compare or parse the message, e.g. commit-lint, changelog or
  `[skip ...]` style checks on the last line, see other text).
- GitHub runs: minimal td-min-trail https://github.com/sankalphs/lci-difftest/actions/runs/48275504586;
  td-pay1 https://github.com/sankalphs/lci-difftest/actions/runs/48275133728.
- Minimal fixture `fixtures/td-min-trail` (one new-branch commit, message
  `t1 subject  \n\nbody line   \nend\t \n\n  \n`):
  - GitHub (both OS): `head_commit.message` and `commits[0].message` = `"t1 subject  \n\nbody line   \nend"`
    (only the end is trimmed; trailing spaces of inner lines stay).
  - lci (Windows and WSL): `"t1 subject  \n\nbody line   \nend\t \n\n  "`.
  - Repro: `python findings/td_tool.py run td-min-trail`. Workflow: one step
    `print(json.dumps(os.environ['MSG']))` with `MSG: ${{ github.event.head_commit.message }}`.
- td-pay1 commit message bytes `a1 trailing blanks \t \n\n  \n` (fast-forward push, `commits[0]`):
  - GitHub: `"a1 trailing blanks"`.
  - lci: `"a1 trailing blanks \t \n\n  "` (only CR/LF are trimmed).
- Minimal workflow (`fixtures/td-min-trail/.github/workflows/t.yml`):
  ```yaml
  on: {push: {branches: ['fx/td-**']}}
  jobs:
    msg:
      strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - shell: python
          env: {MSG: '${{ github.event.head_commit.message }}'}
          run: |
            import json, os
            print('DIFF::hc_msg=' + json.dumps(os.environ['MSG']))
        - shell: bash   # planted: the subject without the trailing blanks of the whole message
          run: test "${{ github.event.head_commit.message }}" = "t1 subject  "
  ```
- Leading blank lines (`\n\nb2 ...`) are kept on both sides; inner `\r` kept on both sides.
- Likely cause: `internal/git/git.go:225` and `:538` (5b2d0a9; main `:184`, `:601`):
  `strings.TrimRight(f[n], "\r\n")`; GitHub trims every trailing whitespace character.
- Duplicate check: none (sankalphs/lci titles; Sathvikar01/lci search "trailing whitespace message"). #470 is
  about U+001E only.

## 2. (low) `GITHUB_EVENT_PATH` file bytes differ: `<`, `>`, `&` are written as `\u003c`, `\u003e`, `\u0026`, and on Windows the file has LF line ends (GitHub CRLF)

- OS: both (escapes); Windows (line ends). Severity: low: JSON parsers read the same values (`github.event` and
  the parsed file match GitHub), but text tools on the raw file (`grep '"message": "a <b>"'`, `findstr`) differ.
- GitHub runs: minimal td-min-esc2 https://github.com/sankalphs/lci-difftest/actions/runs/48275717702;
  td-pay1 https://github.com/sankalphs/lci-difftest/actions/runs/48275133728.
- Minimal fixture `fixtures/td-min-esc2` (message `esc <b>&amp; x`), planted step
  `grep -q '"message": "esc <b>&amp; x"' "$GITHUB_EVENT_PATH"`:
  - GitHub: passes on ubuntu-latest and windows-latest (raw `<b>` 2x, `&amp;` 2x; Windows file has CRLF).
  - lci: the grep step fails on Windows and WSL (exit 1, false red): file holds `\u003cb\u003e` and
    `\u0026amp;`; Windows file has LF.
  - Repro: `python findings/td_tool.py run td-min-esc2`.
- Minimal workflow (`fixtures/td-min-esc2/.github/workflows/t.yml`, commit message `esc <b>&amp; x`):
  ```yaml
  on: {push: {branches: ['fx/td-**']}}
  jobs:
    raw:
      strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - shell: python
          run: |
            import os
            raw = open(os.environ['GITHUB_EVENT_PATH'], 'rb').read()
            print('DIFF::lt_raw=%d' % raw.count(b'<b>'))
            print('DIFF::crlf=%s' % (b'\r\n' in raw))
        - shell: bash
          run: |
            grep -q '"message": "esc <b>&amp; x"' "$GITHUB_EVENT_PATH"
  ```
- td-pay1 commit message `b1 lt <b>&amp; ...`: GitHub file holds raw `<b>&amp;`; lci file holds `\u003cb\u003e\u0026amp;`.
  On windows-latest the GitHub file has CRLF line ends; lci writes LF. Indent (2 spaces), no BOM, no final newline,
  `\u2028` escape and raw U+007F match.
- Likely cause: `internal/runner/leg.go:297` (5b2d0a9; main `:410`): `json.MarshalIndent(c.Github.Event, "", "  ")`
  uses Go's default HTML escaping (no `SetEscapeHTML(false)`) and no CRLF on Windows.
- Duplicate check: none. #315 is about `toJSON` in server-evaluated expressions, not the event file.

## 3. (low) Push payload keeps a commit message of any length; GitHub cuts `commits[].message` and `head_commit.message` to 65535 UTF-8 bytes plus `…`

- OS: both. Severity: low (very long messages are rare; scripts that read the end of the message, e.g. trailers
  like `Signed-off-by:` or release notes, see text that GitHub does not give).
- GitHub runs: td-min-long2 https://github.com/sankalphs/lci-difftest/actions/runs/48276038801 (ASCII),
  td-min-long3 https://github.com/sankalphs/lci-difftest/actions/runs/48276872668 (non-ASCII, unit check).
- Minimal fixture `fixtures/td-min-long2`: one new-branch commit whose message is 108025 characters (subject,
  1500 lines of 67 chars, `END`). The step reads the event file and prints the length, the last 12 characters and a
  sha256 prefix of the message.
  - GitHub (ubuntu-latest and windows-latest): length 65536, ends with `…` (U+2026); the hash equals
    `sha256(message[:65535] + "…")`. Same value in `${{ github.event.head_commit.message }}`.
  - lci (Windows and WSL): length 108025, ends with `\nEND`.
  - Repro: `python findings/td_tool.py run td-min-long2`.
- Minimal workflow (`fixtures/td-min-long2/.github/workflows/t.yml`, message 108025 ASCII characters ending `END`):
  ```yaml
  on: {push: {branches: ['fx/td-**']}}
  jobs:
    len:
      strategy: {matrix: {os: [ubuntu-latest, windows-latest]}}
      runs-on: ${{ matrix.os }}
      steps:
        - shell: python
          run: |
            import json, os
            m = json.load(open(os.environ['GITHUB_EVENT_PATH'], encoding='utf-8'))['head_commit']['message']
            print(f'DIFF::hc_len={len(m)}')
            print(f'DIFF::hc_tail={json.dumps(m[-12:])}')
  ```
- Unit (`fixtures/td-min-long3`, ubuntu-latest only; message `u` + 30000 `é` + 30000 U+1F600 + `END`):
  GitHub gives `u` + 30000 `é` + 1383 U+1F600 + `…` = 1 + 60000 + 5532 = 65533 UTF-8 bytes before `…` (one more
  emoji would pass 65535). So the cap is 65535 UTF-8 bytes, cut at a character boundary, then U+2026. lci (WSL):
  the whole message (60004 characters, ends `END`).
- Likely cause: `internal/git/git.go:225` / `:538` (5b2d0a9) keep `%B` as it is; GitHub's payload has a 65535-character
  cap with an ellipsis.
- Duplicate check: none. #134 (GitHub size limits) names expression length/depth, file and run size and (comment) the
  dispatch inputs total, not commit messages. #470 is the U+001E cut.

## Fixtures

| fixture | windows | linux | notes |
|---|---|---|---|
| td-pay1 (ffmix, 8 commits) | 22 diffs + 18 `*_keys` | 23 diffs + 18 `*_keys` | findings 1, 2; rest ADR 0085 / #94 / #207 / #58 (see Ruled out). Run 48275133728 |
| td-min-trail | 2 diffs (+ GitHub windows cancelled by fail-fast) | 2 diffs | finding 1. Run 48275504586 |
| td-min-esc2 | 5 diffs (planted grep red) | 4 diffs | finding 2. Run 48275717702 |
| td-min-long2 | 7 diffs | 7 diffs | finding 3. Run 48276038801 |
| td-mut | MATCH (GitHub windows reader cancelled by fail-fast) | MATCH | step rewrites event.json: later steps' `github.event` unchanged, file change seen in the same job only, next job gets a fresh file. Run 48275734771 |
| td-min-long3 | skipped (ubuntu only) | 6 diffs | finding 3 unit (65535 UTF-8 bytes). Run 48276872668 |
| td-min-esc, td-min-long | void | void | my fixture errors (YAML `: ` in plain scalar; `length()` is not a function: GitHub 0 jobs too) |

## Comment candidates

None. The other differences are documented (ADR 0085) or already filed (#58, #94, #207).

## Notes

- Commit dates before 1970 cannot be compared: GitHub refuses the push (`badDate: invalid author/committer line`,
  fsck in index-pack). Year 2040 dates match.
- Not run by TD, and what covers it: pull_request (synthetic ADR 0032 payload without `--pr`; replays: YI, WR,
  #76, #177); workflow_dispatch payload (yd.md, WM, XP, #109-#111); force push and new-branch `commits`/`compare`
  (#119, U, WE); tag push `base_ref`/`compare`/`commits` (#271, XQ, WB); author date != committer date (#118); run-name
  (#292, never evaluated on 5b2d0a9); `deleted: true` (GitHub starts no run on a delete). Finding 2 was confirmed on
  push only; other events use the same writer (`leg.go:297`) but were not run.
- Exposure: the td-pay1 step had `E_EVENT: ${{ toJSON(github.event) }}` in `env:`. GitHub prints a step's `env:`
  block in the job log, so the public logs of run 48275133728 (jobs 148202806577, 148202806926) hold the `pusher`
  and `sender` values of the pushing account. The local copies `out/td-pay1/gh-*.log` are scrubbed (block replaced).
  The orchestrator may delete the GitHub logs: `gh api -X DELETE repos/sankalphs/lci-difftest/actions/runs/48275133728/logs`.
  The other td fixtures print only own commit data.
- Timestamps match here because author date = committer date; with different dates the timestamp differs by #118
  (fixed on main after 5b2d0a9).

## Checked and matching

td-pay1 (fast-forward push of 8 new commits: 2 lines of history with interleaved dates, merge head):
- `commits` count 8 and order (`a1,b1,a2,a3,a4,b2,'',Merge`, git date-walk reversed) match GitHub.
- `distinct` true for all new commits; `before`/`after`/`ref`/`base_ref: null`/`created`/`deleted`/`forced` values
  and JSON types; `compare` shape `compare/<12>...<12>`; top-level keys.
- Timestamps when author date = committer date: zones `+05:30`, `-08:00`, `Z` (UTC), `+14:00`, `+05:45`,
  `-03:30`, `+02:00`, `+01:00`, year 2040: identical text.
- Messages: `<b>&amp; "q" \`, U+2028/U+2029, U+007F, CR-only line, CRLF end, leading blank lines, empty message,
  `encoding ISO-8859-1` header (re-encoded to UTF-8, also author name), invalid UTF-8 without header (U+FFFD per
  byte, also author name), unicode in merge message: identical.
- `head_commit` = last commit; `tree_id`, `url` shape; `github.event` expression = parsed event file
  (`toJSON(github.event)` equal on both sides).
- Run identity: `github.run_number`/`run_id`/`run_attempt` are strings of digits; `GITHUB_RUN_*` digits;
  `event_name`, `workflow`, `workflow_ref`, `workflow_sha` = sha, `server_url`, `api_url`, `graphql_url`, and the env
  twins, `GITHUB_REF*`, `GITHUB_REF_PROTECTED=false`, event file name `event.json`.

## Ruled out

- `sender` missing, `repository.id/private/fork/html_url/node_id` missing, `github.actor_id`/`repository_id`/
  `repository_owner_id` empty and the env twins unset: ADR 0085 (no `--hosted` token).
- `head_commit.author/committer` and `commits[].author/committer` have `username: ""` (GitHub: no key for an
  unlinked email): ruled out before (findings/e.md:177, yd.md).
- `github.job_workflow_sha` `""` (GitHub null): #207. `github.repositoryUrl` empty: #94.
  `GITHUB_RETENTION_DAYS` unset: #58 comment / #94 (yd.md).

