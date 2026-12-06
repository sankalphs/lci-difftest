# Findings zp: secrets, configuration variables, log masking

lci `0.0.0-dev+5b2d0a9` on Windows and in WSL Ubuntu-26.04. Secrets and variables on GitHub were dummy repo-level
`ZP_*` values (deleted after the runs). lci got the same values from a `secret_file:` (`zp.env`) and `vars:` in the
fixture's `.lci.yml`.

## 1. A reusable-workflow `secrets:` mapping that reads `secrets.X` gives an empty secret to the called workflow

- OS: both.
- Minimal workflow (`fixtures/zp-min-call-secret-map`):

```yaml
# .github/workflows/caller.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/called.yml
    secrets:
      token: ${{ secrets.ZP_S1 }}
# .github/workflows/called.yml
on:
  workflow_call:
    secrets:
      token:
        required: true
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - shell: bash
        env:
          T: ${{ secrets.token }}
        run: echo "DIFF::token_len=${#T}"
```

`.lci.yml`: `secret_file: zp.env`; `zp.env`: `ZP_S1=zp-dummy-alpha-7731` (GitHub: repo secret `ZP_S1` with that value).

- Reproduce: `git clone -b fx/zp-min-call-secret-map https://github.com/sankalphs/lci-difftest && cd lci-difftest && lci run --json --os-policy strict --no-cache`
  (or `python harness/difftest.py all zp-min-call-secret-map`).
- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47718140444): `token_len=19`.
- Actual (lci, Windows and Linux): `token_len=0`. `result.missing_secrets` is empty, so nothing says why.
  A literal (`token: abc`) or `${{ github.ref_name }}` value is passed correctly. `secrets: inherit` works.
  Also seen in `fixtures/zp-reuse-secrets` (job `explicit`, run 47717807135).
- Likely cause: the mapping is applied twice. `internal/runner/runner.go:485` builds the base context with
  `planner.JobContext`, which already calls `CallContext` (`internal/planner/plan.go:325`) and so replaces
  `c.Secrets` with the mapped set (`plan.go:419-436`). Then `runner.go:511` calls `planner.CallContext(base, ..., true)`
  again: the caller scope now holds the mapped secrets (`TOKEN`, `GITHUB_TOKEN`), not the repository's `ZP_S1`, so
  `${{ secrets.ZP_S1 }}` reads `""`. (`with:` values that read `inputs.*` may hit the same double mapping; not tested.)
- Duplicates: none found (`gh issue list -R sankalphs/lci --search "secrets mapped called workflow"`, `"secret mapping reusable"`;
  Sathvikar01/lci #626/#542 are about `missing_secrets` and nested inherit, not this).
- Worth an issue: yes (high: the most common way to pass a secret to a reusable workflow does not work).

## 2. Secret masks are not trimmed: a padded secret, an indented line of a multi-line secret, or an `::add-mask::` value with trailing blanks leaks

- OS: both.
- Minimal workflow (`fixtures/zp-min-mask-trim`):

```yaml
on: push
jobs:
  trim:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    outputs:
      out: ${{ steps.s.outputs.out }}
    steps:
      - id: s
        env:
          MULTI: ${{ secrets.ZP_MULTI }}   # "zp-line-one\n  zp-line-two-indented\nzp-line-three"
        run: |
          echo "::add-mask::zp-trail  "
          echo "DIFF::addmask_bare=[zp-trail]"
          echo "DIFF::secret_line_bare=[zp-line-two-indented]"
          echo "out=zp-line-two-indented" >> "$GITHUB_OUTPUT"
  read:
    needs: trim
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::out=[${{ needs.trim.outputs.out }}]"
```

`zp.env`: `ZP_MULTI="zp-line-one\n  zp-line-two-indented\nzp-line-three"`.

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47718149436): `addmask_bare=[***]`,
  `secret_line_bare=[***]`, and the job output is skipped (`out=[]`, warning `Skip output 'out' since it may contain secret.`).
- Actual (lci): `addmask_bare=[zp-trail]`, `secret_line_bare=[zp-line-two-indented]`, `out=[zp-line-two-indented]`.
- More cases (`fixtures/zp-secrets-ctx`, run 47717793301; `fixtures/zp-mask-cmds`, run 47717797771):
  - secret `ZP_PAD` = `"  zp-padded-val  "`: GitHub `[zp-padded-val]` -> `[***]`, `[$PAD]` -> `[  ***  ]`; lci `[zp-padded-val]`
    (leak) and `[***]`. A job output `zp-padded-val` is skipped on GitHub and passed by lci.
  - `pre   zp-line-two-indented post`: GitHub `pre   *** post`, lci `pre *** post` (lci masks the blanks too).
  - `::add-mask::zp-ml-c%0A  zp-ml-d  `: GitHub masks `zp-ml-d`; lci does not (`[zp-ml-d]`), and masks `[  zp-ml-d  ]` as `[***]`.
- Likely cause: `internal/runner/output.go:44` (`masker.add`) registers the value and its lines as they are. The runner
  trims: the worker adds `value.Trim()` and each line `.Trim()` for secrets, and the add-mask value is trimmed too
  (GitHub masked `zp-trail` after `::add-mask::zp-trail  `).
- Duplicates: none (`--search "mask trim"`, `"whitespace mask"` on both repos). #32 is encoded forms, not this.
- Worth an issue: yes (a secret value leaks to the log and to `needs.*.outputs`).

## 3. Secrets that a reusable-workflow call maps (literal or expression value) are not masked in the called jobs

- OS: both.
- Minimal workflow (`fixtures/zp-min-call-secret-mask`):

```yaml
# caller.yml
on: push
jobs:
  call:
    uses: ./.github/workflows/called.yml
    secrets:
      token: zp-literal-secret-val
  read:
    needs: call
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::out=[${{ needs.call.outputs.out }}]"
# called.yml
on:
  workflow_call:
    secrets:
      token:
        required: true
    outputs:
      out:
        value: ${{ jobs.show.outputs.out }}
jobs:
  show:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    outputs:
      out: ${{ steps.s.outputs.out }}
    steps:
      - id: s
        shell: bash
        env:
          T: ${{ secrets.token }}
        run: |
          echo "DIFF::t_len=${#T}"
          echo "DIFF::printed=[zp-literal-secret-val]"
          echo "out=zp-literal-secret-val" >> "$GITHUB_OUTPUT"
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47718313973): `printed=[***]`, job output
  skipped (`out=[]`).
- Actual (lci): `printed=[zp-literal-secret-val]`, `out=[zp-literal-secret-val]`.
- Also `fixtures/zp-reuse-secrets` (run 47717807135): with `zp_in: ${{ github.ref_name }}` GitHub masks the branch name
  in the called job (`ref=[***]`); lci prints `fx/zp-reuse-secrets`.
- Note: GitHub masks a mapped secret only in a job that reads it (the first try without `env: T: ${{ secrets.token }}`,
  run 47718145021, was not masked on GitHub either).
- Likely cause: `internal/runner/runner.go:207-209` adds only the run's own secrets (`r.secrets`) to the masker. The
  values of `secrets:` mappings (`internal/planner/plan.go:419-436`) are never added to the leg masker
  (`runner.go:376`, `masker: r.masker.clone()`), and `jobOutputs` (`internal/runner/leg.go:327`) checks only that masker.
- Duplicates: none found.
- Worth an issue: yes (medium). Probably fix together with finding 1.

## 4. No runner warnings for skipped secret job outputs and an empty `::add-mask::`

- OS: both. Fixture `fixtures/zp-min-mask-warnings` (run https://github.com/sankalphs/lci-difftest/actions/runs/47718153797),
  also `zp-secrets-ctx` and `zp-mask-cmds`.

```yaml
on: push
jobs:
  warn:
    strategy:
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    outputs:
      out: ${{ steps.s.outputs.out }}
    steps:
      - id: s
        shell: bash
        run: |
          echo "::add-mask::"
          echo "::add-mask::zp-warn-mask"
          echo "out=zp-warn-mask" >> "$GITHUB_OUTPUT"
```

- Expected (GitHub): warning annotations `Can't add secret mask for empty string in ##[add-mask] command.` and
  `Skip output 'out' since it may contain secret.` (`python findings/o_annot_cmp.py zp-min-mask-warnings`).
- Actual (lci): no annotation and no `result.warnings` entry. The output is dropped silently (`leg.go:327`), so an
  agent cannot see why `needs.*.outputs.out` is empty.
- Duplicates: #99 (runner-made annotations missing) is the umbrella. Suggest a comment on #99, not a new issue.

## 5. A job output that equals a secret the job does not read is dropped by lci; GitHub passes it

- OS: both (shown on the Linux leg; the masker is the same code on Windows).
- Minimal workflow (`fixtures/zp-min-unref-secret`, `ref.yml`):

```yaml
on: push
jobs:
  noread:
    runs-on: ubuntu-latest
    outputs:
      lit: ${{ steps.s.outputs.lit }}
    steps:
      - id: s
        run: |
          echo "DIFF::noread=[zp-dummy-alpha-7731]"
          echo "lit=zp-dummy-alpha-7731" >> "$GITHUB_OUTPUT"
  readout:
    needs: noread
    runs-on: ubuntu-latest
    steps:
      - run: echo "DIFF::out_len=$(printf %s '${{ needs.noread.outputs.lit }}' | wc -c)"
```

`zp.env`: `ZP_S1=zp-dummy-alpha-7731` (GitHub: repo secret `ZP_S1`). Another job of the file reads `secrets.ZP_S1`.

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47718695615): `noread=[zp-dummy-alpha-7731]`
  (not masked: the job does not read the secret, so the runner does not get it), `out_len=19` (output passed).
- Actual (lci): `noread=[***]`, `out_len=0`: the output is dropped silently. The same happens in a workflow file that
  never reads the secret (`unref.yml`, run https://github.com/sankalphs/lci-difftest/actions/runs/47718695621:
  GitHub prints the value, lci `***`).
- Likely cause: `internal/runner/runner.go:207-209` adds every given secret to the run masker, and every leg clones it
  (`runner.go:376`); `jobOutputs` (`internal/runner/leg.go:327`) drops any output that this masker changes. GitHub gives
  a job only the secrets that the job reads (`secretRefs` in `internal/runner/secrets.go` already computes that set).
- Design note: ADR 0033/0034 says "secrets masked in every job" on purpose. Masking the log more is safe; dropping a
  job output changes `needs.*.outputs` and the result. A fix can keep the wider log mask but check job outputs only
  against the job's own secrets (`secretRefs`) and `::add-mask::` values.
- Duplicates: none found. Worth an issue: maybe (low); the trigger is a non-secret value equal to a secret value.

## Ruled out (not reported)

- `secrets.GITHUB_TOKEN` / `github.token` empty in lci: ADR 0034 (no automatic token). Markers ignored.
- The log side of finding 5 alone (lci masks a repository secret in jobs that do not read it): ADR 0033/0034 design, safer.
- lci step logs have no `Run ...` script header and `env:` block (GitHub shows them, with masked values). Design. The
  output lines (`::stop-commands::***`, `::add-mask::zp-stopped-mask` while stopped, `::***::`, short tokens) are the
  same text on both sides (`zp-mask-cmds` stop job, GitHub log vs lci `.git/lci/runs/.../stop/0/1.log`).
- Annotation title with a secret: GitHub keeps the title unmasked (`zp zp-dummy-alpha-7731`); lci masks it (`zp ***`).
  lci is safer; GitHub behaviour looks like a GitHub gap.
- `zp-secrets-ctx` `compsec (windows-latest)`: GitHub cancelled it by fail-fast after the ubuntu leg failed. Both sides
  fail a composite action that reads `secrets.*` (GitHub: `Unrecognized named-value: 'secrets'`).
- `caller.yml/<call>` "only in lci" rows: the harness lists lci's caller job, which GitHub does not show.
- Matched on both hosts: secret/var name case (`secrets.zp_s1`, `secrets['Zp_S1']`, `vars.zp_var1`), missing secret
  and var (`""`, `toJSON(vars.X)` = `null`), padded and multi-line vars (not masked), secrets with spaces, JSON
  secrets and `fromJSON(secrets.X).k` (not masked), step names with secrets, step outputs with secrets,
  `::add-mask::` with spaces, leading blanks before `::`, `::ADD-MASK::`, properties, `%0A`, `%25` rules, 1- and
  2-character masks, masks that hit `DIFF::` markers, masks from a composite action for later steps, add-mask under
  `::stop-commands::`, stop token masking, masks of a job not in other jobs, job outputs with masked values (whole,
  part, line, short, leading-blank command), secrets in step `timeout-minutes`/`continue-on-error`/`with:`/
  `working-directory`, `secrets: inherit`, required secret mapped to an empty value.
- lci refuses at load, like GitHub's validation: `secrets.*` in step `if:`, job `if:`, `runs-on`, job
  `continue-on-error`, job/workflow `concurrency`, `strategy.matrix`, job `name`, job `timeout-minutes`,
  `defaults.run`, `run-name`, `environment`; a missing required secret in an explicit mapping; an undefined secret
  name in a mapping. GitHub refuses each one too (`fixtures/zp-gh-refused`, one file per case, 0 jobs on GitHub):
  step if 47718690951, job if 47718697526, runs-on 47718692066, job continue-on-error 47718693305, job concurrency
  47718698537, matrix 47718699690, job name 47718694403, job timeout 47718695398, defaults.run 47718700759,
  environment 47718696573, workflow concurrency 47718702997 (all `failure`); missing required secret 47718704300,
  undefined mapped secret 47718704487 (`startup_failure`); `run-name` with secrets: GitHub made no run at all.
  Run URLs: `https://github.com/sankalphs/lci-difftest/actions/runs/<id>`.

## Fixtures

| fixture | windows | linux |
|---|---|---|
| zp-secrets-ctx | 10 diffs (findings 2; compsec ruled out) | 8 diffs (finding 2) |
| zp-mask-cmds | 3 diffs (finding 2) | 3 diffs (finding 2) |
| zp-secrets-where | MATCH | MATCH |
| zp-reuse-secrets | 11 diffs (findings 1, 3; 5 caller rows) | 12 diffs (findings 1, 3; 5 caller rows) |
| zp-reuse-req | 1 diff (caller row) | 1 diff (caller row) |
| zp-min-call-secret-map | 2 diffs (finding 1; caller row) | 2 diffs (finding 1; caller row) |
| zp-min-call-secret-mask | 2 diffs (finding 3; caller row) | 3 diffs (finding 3; caller row) |
| zp-min-mask-trim | 2 diffs (finding 2) | 3 diffs (finding 2) |
| zp-min-mask-warnings | MATCH (annotations: finding 4) | MATCH (annotations: finding 4) |
| zp-min-unref-secret | MATCH (no Windows jobs) | 3 diffs (finding 5; 2 log-only, ruled out) |
| zp-gh-refused | lci refuses (config.workflow_invalid), GitHub refuses each file | same |
