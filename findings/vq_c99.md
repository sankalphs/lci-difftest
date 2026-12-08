Found by differential testing (lci 5b2d0a9): (low) File-command errors make error annotations on GitHub; lci makes none.
GitHub adds two `error` annotations for each file that a step wrote in a bad form: `Unable to process file command
'<env|output|state>' successfully.` and the cause, for example `Invalid format 'noequals'`, `Invalid value. Matching
delimiter not found 'EOF'`, `Invalid format 'VQ_D<<'. Name must not be empty and delimiter must not be empty`,
`Value cannot be null. (Parameter 'name')` (for `=x`). A GITHUB_ENV `NODE_OPTIONS=...` line gives one `error`
annotation `Can't store NODE_OPTIONS output parameter using '$GITHUB_ENV' command.` while the step stays green.
Fixture `vq-fc3` (`errs.yml`), run https://github.com/sankalphs/lci-difftest/actions/runs/48108002225 (jobs
147624934141, 147624934347: 13 annotations each; `hard` jobs 147624934215, 147624933701: 2 each).
lci gives the same step outcomes, env and outputs on Windows and WSL, but `result.annotations` is empty. The cause is
only in the step log (`##[error]GITHUB_ENV: line 2: no line with the delimiter ends the value of VQ_X`) and in
`failures[].error`; the NODE_OPTIONS refusal is only a log line.
