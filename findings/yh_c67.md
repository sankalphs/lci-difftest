More evidence from differential testing (YH, lci 5b2d0a9, Windows and WSL):

(checkout `ref` output for a SHA ref): GitHub v5, v6 and v7 also give an empty `ref` output for a SHA ref (run [47822527148](https://github.com/sankalphs/lci-difftest/actions/runs/47822527148), job `outv`). A 40-hex upper-case SHA ref is a success on both; GitHub's `ref` output is not the upper-case input (value not printed; probably empty, as for a lower-case SHA), lci outputs the input text (yh-ref `upper40`).
