More evidence from differential testing (YL, lci 5b2d0a9):

(problem matchers ignored): the remote `actions/setup-dotnet@v4` registers its `csc` matcher. GitHub annotates `CS0168` as a warning (and as an error with `-warnaserror`) and the planted `CS1002`/`CS1525` errors on `lib/Calc.cs`. lci makes none of these annotations. All step outcomes and exit codes match. Run https://github.com/sankalphs/lci-difftest/actions/runs/47833707655 (`python findings/o_annot_cmp.py yl-dotnet`).
