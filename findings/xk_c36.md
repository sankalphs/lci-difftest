Related: an empty `workflow_call` output is dropped from `needs.<call>.outputs` also when the called job succeeds. Fixture `xk-min-calloutskip`.

- OS: both
- Fixture: `xk-min-calloutskip` (s1-s3 differ; s4 is the control: a call skipped by the caller's `if: false` gives `{}` on both).
  Also `xk-fuzz1` h07, h08 and `xk-fuzz2` r01, r48, r70.
- GitHub: s1 https://github.com/sankalphs/lci-difftest/actions/runs/47744632304 , s2 https://github.com/sankalphs/lci-difftest/actions/runs/47744632363 ,
  s3 https://github.com/sankalphs/lci-difftest/actions/runs/47744632340 , s4 https://github.com/sankalphs/lci-difftest/actions/runs/47744632460

```yaml
# _two.yml
on:
  workflow_call:
    inputs:
      skip: {type: boolean, default: false}
      set: {type: boolean, default: true}
    outputs:
      o: {value: "${{ jobs.inner.outputs.o }}"}
      q: {value: "${{ jobs.other.outputs.q }}"}
jobs:
  inner:
    if: ${{ !inputs.skip }}
    runs-on: ubuntu-latest
    outputs: {o: "${{ steps.s.outputs.o }}"}
    steps:
      - id: s
        run: if [ "${{ inputs.set }}" = "true" ]; then echo "o=x" >> "$GITHUB_OUTPUT"; fi
  other:
    runs-on: ubuntu-latest
    outputs: {q: "${{ steps.s.outputs.q }}"}
    steps: [{id: s, run: echo "q=y" >> "$GITHUB_OUTPUT"}]
# s3.yml (inner runs, sets no output); s1 uses with: {skip: true}
on: push
jobs:
  k: {uses: ./.github/workflows/_two.yml, with: {set: false}}
  d:
    needs: [k]
    if: ${{ always() }}
    runs-on: ubuntu-latest
    steps: [{run: "echo '[${{ needs.k.outputs.o }}][${{ needs.k.outputs.o == null }}][${{ toJSON(needs.k.outputs) }}]'"}]
```

Steps: `python findings/xk_tool.py local xk-min-calloutskip windows all` (and `wsl`), `gh`, `cmp`.

Expected (GitHub): s1 and s3 `{"o": "", "q": "y"}`; s2 (only job skipped, call result `skipped`) `{"o": ""}`. Every declared
`workflow_call` output is listed once the called workflow ran, also when its value is empty.

Actual (lci, both hosts): s1 and s3 `{"q": "y"}`; s2 `{}`. `needs.k.outputs.o` is "" and `== null` is true on both, so only
`toJSON(needs)` / `toJSON(needs.<call>.outputs)` and `.*` over them differ.
Plain job outputs are different on GitHub: an empty job output is left out (h03 `needs.a.outputs` has no `p`), and lci matches that.
So lci applies the plain-job rule to call outputs.

Likely cause: the outputs of the call result job (ADR 0078: "Its outputs are `on.workflow_call.outputs`") go through the same
empty-value filter as job outputs; runner call leg (`internal/runner/runner.go:516`, `callConclusion` at `runner.go:992` and the
call output mapping). GitHub keeps empty `workflow_call` outputs.

Duplicate check: "skipped called job outputs", "workflow_call outputs empty", "call outputs skipped", "reusable outputs missing key"
on sankalphs/lci and Sathvikar01/lci: no match. Closest: #36 (failed call outputs lost), #207 (toJSON unknown key "" vs null,
another context), S#686 (output without value passes loading). Could be a comment on #36.

lci version: 5b2d0a9 (Windows and WSL, same result).
