# UI: step and job summaries (`GITHUB_STEP_SUMMARY`)

lci 0.0.0-dev+5b2d0a9 (Windows and WSL). 3 fixtures, 1 new finding (low). Every step result, exit code, size and
raw summary byte that a step can see matches GitHub on both OSes. The other differences are in the summary text that
lci stores (`<step>-summary.md`); they are known (#122, #240, #99, #37) or cosmetic (see Ruled out).

Method: GitHub job summaries cannot be read by API (check-run `output.summary`/`text` are null) or anonymously
(`/actions/runs/<id>/jobs/<job>/summary_raw` is 404; `summary_partial` and `job_groups_batch` hold no summary text).
But the runner writes the masked upload copy next to each summary as `<summary path>-scrubbed`
(`CreateStepSummaryCommand`: it reads the file line by line, masks each line, writes it with `WriteLine`). A post
step of a local JS action (`dumper`, it runs after all main steps) prints the raw bytes (`DIFF::raw.<case>`) and the
`-scrubbed` bytes (`SCRUB::<case>`) of every recorded summary. The lci side is the file that `steps[].summary` names
in `result.json` of the run (`<clone>/.git/lci/runs/<id>/`). Helper: `python findings/ui_lci.py <fixture>` (after
`all`) prints both and marks MATCH/DIFF by exact bytes. (Windows `DIFF` lines are mostly only CRLF: see Ruled out.)

## 1. (low) A multi-line `::add-mask::` value is masked as one `***` in the stored step summary: lci drops the line break(s); GitHub masks each line and keeps the lines

- OS: both. lci 0.0.0-dev+5b2d0a9. Not run on main; by reading main 4e2d132b the masker keeps the whole value too
  (`masker.addMask` = `addValue(v)` + `addLines(v)`), so main should behave the same.
- GitHub runs: https://github.com/sankalphs/lci-difftest/actions/runs/48232316443 (ui-sum2, cases `maskml2`,
  `maskcrlf`, `masktable`), https://github.com/sankalphs/lci-difftest/actions/runs/48231725963 (ui-sum1, `maskml`),
  minimal: https://github.com/sankalphs/lci-difftest/actions/runs/48232492281 (lci `| *** |` row, GitHub `| ***` + `*** |`, both OSes).
- Minimal fixture `fixtures/ui-min-maskml` (branch `fx/ui-min-maskml`):

  ```yaml
  - shell: bash
    run: |
      echo "::add-mask::uimin1%0Auimin2"
      printf '| k |\n|---|\n| uimin1\nuimin2 |\n| end |\n' >> "$GITHUB_STEP_SUMMARY"
  ```

- Expected (GitHub, the uploaded `-scrubbed` copy): `| k |\n|---|\n| ***\n*** |\n| end |\n` (CRLF on Windows): 5 lines,
  each line of the value masked by itself.
- Actual (lci `<step>-summary.md`): `| k |\n|---|\n| *** |\n| end |\n`: 4 lines. lci matched the whole value
  `uimin1\nuimin2` across the line break and wrote one `***`, so the table row changes. Same for
  `uimlA1\n\nuimlB2` (GitHub `***\n\n***`, lci `***`: 2 lines lost) and `uicrA1\r\nuicrB2` (GitHub `***\r\n***`,
  lci `***`).
- No value leaks: lci masks the same characters; only the line structure of the stored summary differs.
- Repro: `python harness/difftest.py all ui-min-maskml`, then `python findings/ui_lci.py ui-min-maskml`.
- Likely cause: `internal/runner/step.go` `readFileCommands` (5b2d0a9 line 607, main line 789) masks the whole summary
  text with `lr.masker.mask(decodeText(b))`; the masker holds the whole multi-line value as well as its lines
  (`masker.add`/`addMask` + `addLines`, `internal/runner/output.go`). The runner masks the summary one line at a time
  (`streamReader.ReadLine()` + `SecretMasker.MaskSecrets(line)`), so a value with a line break never matches there.
  Fix: mask the summary line by line (split at CRLF, CR, LF), as the runner does.
- Duplicate check: `multi-line secret`, `multi-line value mask`, `mask lines`, `masked as one`, `mask newline` on
  sankalphs/lci (limit 15), then `add-mask summary`, `multi-line in:title`, `line break mask`, `mask in:title`,
  `STEP_SUMMARY` (limit 100) on sankalphs/lci and `multi-line mask`, `summary`, `mask` on Sathvikar01/lci: none. Related: #174 (multi-line secret lines not
  trimmed), #240 (adjacent matches, see Notes).
- Severity: low (display only, no leak).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| ui-sum1 | MATCH (summary text: CRLF/normalization only, #122 cases, finding 1) | MATCH (summary text: #122 cases, finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/48231725963 |
| ui-sum2 | 2 diffs (#37 call job names); summary text: finding 1, #240 | same | https://github.com/sankalphs/lci-difftest/actions/runs/48232316443 |
| ui-min-maskml | MATCH (summary text: finding 1) | MATCH (summary text: finding 1) | https://github.com/sankalphs/lci-difftest/actions/runs/48232492281 |

## Comment candidates

- **#122** (closed: file-command decoding): the step summary goes through the same `decodeText` at 5b2d0a9 and showed
  the same three differences against GitHub's uploaded copy (ui-sum1, run 48231725963): invalid UTF-8 `x\xffy` stays raw
  (GitHub `x�y`); BOM-less UTF-16LE `h\0i\0\n\0` is decoded to `hi` (GitHub keeps the NULs: `h\0i\0\n\0\n`); a
  second U+FEFF inside UTF-16 is removed (GitHub keeps it as `EF BB BF`). main's `decodeText` (envfile.go:124) now
  has `validUTF8`, no BOM-less UTF-16 guess and keeps inner U+FEFF, so the summary side is fixed on main too. Only
  worth a note that the fix also covers summaries (no action needed).

## Notes

- #240 (adjacent masks) also shows in summaries: `::add-mask::uijo%0Ain42` and the text `uijoin42` give `***` on
  GitHub and `******` in lci (ui-sum2 `maskjoin`).
- Over 1 MiB (ui-sum1 job `big`: run step at 1,048,577 bytes, composite inner step, JS action post, failed
  `continue-on-error` step at 1100 KiB): GitHub makes 4 error annotations (`got 1024k`, `got 1100k` x3), lci prints the
  same 4 texts as `##[warning]` lines with no annotation: #99 (level, no annotation, no "For more information" suffix).
  A summary of exactly 1 MiB or just under was not run (it hung a GitHub job before, yk.md).
- lci shows a summary only as the `<step>-summary.md` file and `steps[].summary` in `result.json` of the run
  directory; no `internal/cli` code at 5b2d0a9 reads a step's `Summary` or `summary.md` (git grep), so no command prints a summary. A leg-cache hit has no steps and so no summaries (ADR 0037 design).
- `SCRUBCOUNT` (number of `*-scrubbed` files in `_runner_file_commands` when the dumper post runs) on GitHub: 31 in
  job `sum`, 2 in job `fail`; lci makes none. Internal runner file, not compared. (`ui_lci.py` prints `#count` of
  the last job log it read per OS only.)
- The `-scrubbed` trick works because the runner leaves the copy on disk; a later runner may delete it.
- `ui_lci.py` reads `result.json` from the harness clones (`<clone>/.git/lci/runs`); the clones are deleted, so
  rerun `python harness/difftest.py all <fixture>` first.
- Not run: `@actions/core` summary API (`core.summary.write()` and `write({overwrite: true})` are covered by wi.md;
  `addHeading`/`addTable` only build text in node; `emptyBuffer` and `filePath()` errors (unset or unwritable
  file) were not run); a summary of exactly 1 MiB or just under (it hung a GitHub job before, yk.md); a
  `secrets.*` multi-line secret (finding 1 uses `::add-mask::`; the masker path is the same).

## Checked and matching

- Per-step summary file (ui-sum1, ui-sum2, both OSes): content of the uploaded/stored summary for a failed
  `continue-on-error` step, a step that fails the job and an `if: always()` step after it (file empty at start: `falways.size0=0`), a
  step stopped by `timeout-minutes` (its summary is kept on both), composite inner steps, a composite with an inner
  node action (main and inner post), a local node action main and post, a reusable-workflow callee job (files empty at
  start: `k1.size0=0`, `k2.size0=0`; mask applied).
- Deleted or truncated summary: nothing uploaded on both. A background process that appends after the step ended:
  upload holds only the text present at step end on both; the later raw file has the late text on both
  (`raw.bg` = `early\nlate\n`, hex `6561726c790a6c6174650a`, Windows and Linux).
- A step that writes into an earlier step's summary file: that earlier summary is not uploaded again on both
  (`raw.plain` = `hello\nother\n` on both; scrubbed `plain` = `hello`).
- `GITHUB_STEP_SUMMARY=...` written to `GITHUB_ENV`: the next step still gets its own `step_summary_*` path
  (`after.own=yes`), and the fake path is never created (`fake.exists=no`), both OSes.
- Masking: mask added before or after the write in the same step (masked), mask added in the next step (not masked),
  `::add-mask::` under `::stop-commands::` (not masked), mask inside a UTF-16LE (BOM) summary, padded mask
  `::add-mask::  uipad42  `, mask inside a reusable callee job: same bytes on both (apart from line ends).
- UTF-8 BOM stripped, inner UTF-8 BOM bytes kept, NUL kept, UTF-16LE with BOM decoded: same on both (apart from line
  ends). pwsh `Out-File -Append`: same.
- Over-limit summaries: same steps over the limit, same `got Nk` numbers, steps pass on both (annotation level #99).

## Ruled out

- Line ends and the last newline: GitHub rewrites every line of the uploaded copy with the platform newline (`\n` on
  Linux, `\r\n` on Windows), turns a lone CR into a line end and adds a final newline (`abc` -> `abc\n`); lci stores
  the raw bytes. Markdown renders both the same (CommonMark: CR, LF and CRLF are line endings). Cosmetic, not filed.
- Whitespace-only summary (`   \n`): GitHub uploads it (`-scrubbed` exists); lci stores nothing (`TrimSpace` check).
  Renders as nothing on both. Cosmetic, not filed.
- Invalid UTF-8, BOM-less UTF-16, inner U+FEFF in UTF-16: #122 decoding (fixed on main), see Comment candidates.
- ui-sum2 report diffs: reusable call job names (`call / inner (os)` vs `call (os) / inner`) and the extra `call`
  job row: #37.
