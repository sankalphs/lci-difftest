Two more runner warnings that lci does not make (lci 5b2d0a9, Windows and WSL):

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
