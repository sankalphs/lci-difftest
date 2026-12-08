# VQ: file-command parsing (GITHUB_OUTPUT, GITHUB_ENV, GITHUB_PATH, GITHUB_STATE)

lci version: 5b2d0a9 (Windows and WSL). 5 fixtures, 0 new bugs, 1 comment candidate (#99).

## Fixtures

| fixture | windows | linux | GitHub run |
|---|---|---|---|
| vq-fc1 (forms, life, special, big, state, app) | MATCH (markers); step-list diffs are GitHub API gaps | MATCH except `pwsh_vqtrail` (WSL pwsh 7.7, ruled out) and `lfile` (harness lost the GitHub log; checked by hand: same) | 48106752165, 48106752254, 48106752177, 48106752071, 48106752193, 48106752053 |
| vq-fc2 (node post writes GITHUB_OUTPUT/ENV/PATH; post `with:` re-evaluated) | MATCH | MATCH | 48107483060, 48107483022 |
| vq-fc3 (HOME/TMPDIR/BASH_ENV/SHELLOPTS in every shell; file-command errors) | MATCH; annotations differ (comment on #99) | MATCH; same | 48108002139, 48108002225 |
| vq-fc4 (output/env values that contain `${{ }}` text) | MATCH | MATCH | 48108345395 |
| vq-fc5 (node main that exits 1, throws or times out after file commands; post-if always) | MATCH (markers); exit-code line is harness noise (GitHub logs `Node run failed`, not `Process completed`) | MATCH; same noise | 48108789648 |

## Comment candidates

- **#99** (low) File-command errors make error annotations on GitHub (`Unable to process file command 'env'
  successfully.` + the cause; `Can't store NODE_OPTIONS ...` on a green step); lci makes none. Text in
  `findings/vq_c99.md`. Run https://github.com/sankalphs/lci-difftest/actions/runs/48108002225.

## Notes

- Earlier waves covered most parser forms: WD (`wd.md`), WN (`wn.md`), XJ (`xj.md`), XH (`xh.md`). VQ tests the
  rest: ghadelimiter heredocs, delimiter-like value lines, special names (HOME, TMPDIR, BASH_ENV), file and
  directory lifecycle (deleted command dir, read-only, replaced files, deleted RUNNER_TEMP), sizes (1000 outputs,
  1000 env vars, thousands of GITHUB_PATH entries), and state of one local JS action used twice.
- Planted bugs: `vq-fc1` `app/ver.py` splits `v=1=2` at the last `=` (assert fails on both); `vq-fc3` `hard` job
  (unclosed GITHUB_ENV heredoc); `vq-fc4` `bug` job expects the output text `${{ 1 + 2 }}` to be evaluated
  (`test ... = 3` fails on both); `vq-fc5` `rely` job reads a missing job output.
- WSL ran normally for all fixtures (Windows and Linux legs both compared).
- `vq-fc1` `special.yml` stopped after its first check step (my `git config` under `bash -e`); `vq-fc3` `special2`
  repeats it with every shell. The vq-fc1 part that ran matches.
- The harness saved a 0-byte GitHub log for `vq-fc1` `lfile (ubuntu-latest)` (job 147620480476); `gh api
  --allow-escape-sequences repos/sankalphs/lci-difftest/actions/jobs/<id>/logs` fetched it.
- Not tested: a child process that holds GITHUB_ENV open with an exclusive share mode on Windows when the step ends.

## Checked and matching

GitHub values from both legs; lci gave the same on Windows and WSL unless noted.

- GITHUB_OUTPUT (`vq-fc1` forms): `@actions/core`-style `ghadelimiter_<uuid>` heredoc; value lines `xEOFx`, `EOF2`,
  ` EOF`, `EOF ` before the real `EOF` (kept in the value); `lead=  a b  ` (kept); `a=b<<c` (plain); `hd2<<E<<F`
  (delimiter `E<<F`); names `uni_é`, `1lead`, `dot.dash-x`; duplicates (last wins); empty value and empty heredoc;
  `::set-output name=VQ::cmd` plus file `Vq=file` (file value, spelling `VQ`); CRLF heredoc via printf (Linux keeps
  CR in value `v1\r`, Windows strips). `toJSON(steps.h.outputs)` equal (sorted).
- GITHUB_ENV (forms): ghadelimiter heredoc, delimiter-like lines, `vq_case`/`VQ_CASE` (two vars on Linux, one on
  Windows with the last value; `env.vq_case` gives `upper` on Windows), `VQ_EQ==x=`, tabs in value, a heredoc whose
  end line is `D` + CRLF (Linux: unclosed, step fails, entries before apply; Windows: closes).
- Lifecycle (`life.yml`): the step removes `_runner_file_commands` (nothing applies, step passes; next step gets new
  files); `chmod a-w` on GITHUB_ENV/GITHUB_OUTPUT (applied); files replaced with `mv` (new content applies);
  GITHUB_ENV truncated (nothing); RUNNER_TEMP emptied or removed (next step: RUNNER_TEMP exists, event file exists,
  file commands work).
- Sizes (`big.yml`): 1000 outputs and 1000 GITHUB_ENV variables in one step (count, hash, last value).
  GITHUB_PATH with 1000, 4000 and 16000 fixed entries: Linux 16000: the same later steps fail on both (GitHub log:
  E2BIG); Windows 4000 and 16000: bash, python and the last bash step fail to start on both (GitHub exit code
  -1073741801, lci 3221225495: the same 0xC0000017, unsigned in lci = #72), pwsh and cmd run. Same outcomes and counts.
- GITHUB_PATH tools (`ptools`): forward-slash entry on Windows, entry with a space, entry with trailing blanks (only
  cmd finds it on Windows), `;` in a Windows entry and `:` in a Linux entry (not found): bash, python
  `shutil.which`, pwsh `Get-Command` and cmd `where` agree.
- Special names (`special.yml`): GITHUB_ENV `HOME`, `TMPDIR`, `BASH_ENV` under RUNNER_TEMP: bash `$HOME`, `~`,
  `mktemp` dir and BASH_ENV sourcing agree.
- GITHUB_STATE (`state.yml`): one local node action used twice: each post sees only its own state; `::save-state`
  then file (file wins); command-only name; heredoc; `Mixed`/`mixed` (last value, first spelling); 200 000-char
  state (Linux: the post of that step fails on both, GitHub log E2BIG; Windows: passes on both).
- Node post file commands (`vq-fc2`): a post's GITHUB_OUTPUT and `::set-output` do not change `steps.<id>.outputs`
  or job outputs; a post's GITHUB_ENV reaches later posts, a later post's re-evaluated `with:`
  (`${{ env.X }}`, `${{ steps.b.outputs.* }}`), and job `outputs:` (`env.X` = the last post's value); a post's
  GITHUB_PATH reaches later posts.

- Special names in every shell (`vq-fc3` special2): GITHUB_ENV `HOME`, `TMPDIR`, `BASH_ENV`, `LANG=C`,
  `PYTHONDONTWRITEBYTECODE`, `MSYS`, `SHELLOPTS` with `noclobber` (bash imports it; `>` over a file fails):
  `git config --global --list` rc 128 (no global file under the new HOME), python `HOME`/`tempfile`, pwsh
  `$env:HOME`/`$env:TMPDIR`, cmd, `shell: sh` (BASH_ENV not sourced on Linux, sourced on Windows), `shell: bash {0}`
  (sourced). Same on both sides.
- File-command errors (`vq-fc3` errs): `noequals`, unclosed heredoc in GITHUB_OUTPUT, `NODE_OPTIONS` (refused, step
  green, other lines apply), `=x` in GITHUB_ENV and GITHUB_OUTPUT + bad GITHUB_STATE line + a good GITHUB_PATH line in
  one step (PATH applies, step fails), `VQ_D<<` (empty delimiter): outcomes, conclusions and env match; the output
  `o1` written before the unclosed heredoc is kept on both (read in the GitHub and lci step logs). An
  unclosed GITHUB_ENV heredoc without continue-on-error fails the job on both.
- Values with expression text (`vq-fc4`): `${{ 1 + 2 }}`, `${{ github.event_name }}`, `$${{ 'a' }}`, an unterminated
  `${{`, `}} and {{`, from GITHUB_OUTPUT and GITHUB_ENV, used in step `env:`, inline in `run:`, in `with:` of a node
  action, through a composite input (env and inline) and composite outputs, in job outputs and `needs.*.outputs`,
  `format(<output>, 'x')` with `{{`/`}}` in the runtime format string, `fromJSON(<output>).a`: never evaluated again,
  same text on both.
- Failed node main (`vq-fc5`): a local node action writes GITHUB_STATE, `::save-state`, GITHUB_ENV, GITHUB_OUTPUT,
  `::set-output` and GITHUB_PATH, then exits 1, throws, or hangs until `timeout-minutes: 1`: all file commands and
  commands apply (outputs, env context, PATH order), outcomes `failure`, and each post (`post-if: always()`) sees its
  own state, every env value and every PATH entry. Same on both.

## Ruled out

- `vq-fc1` `ptools` Linux `pwsh_vqtrail`: GitHub `none`, lci `found`. WSL has pwsh 7.7, which finds a tool in a
  PATH entry with trailing blanks also outside lci (checked with a plain WSL script). Environment, not lci.
- `vq-fc1` `lfile (ubuntu-latest)`: the harness saved an empty GitHub log (the API refused escape sequences). The
  log fetched again with `gh api --allow-escape-sequences` shows the same markers as lci.
- Step-list diffs: in all five reports the GitHub step lists are `[]` or hold `None` results (the harness's jobs
  API data was partial; one call failed with `CalledProcessError`, `out_vq_1.log`). Step results were compared only
  through markers (`steps.*.outcome` printed by later steps) and job conclusions.
