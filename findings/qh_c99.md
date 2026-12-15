Checked on main 138b83f2: Two runner-made error annotations are still missing in lci. (1) A refused
`::stop-commands::` token (empty, `pause-logging` or a command name): GitHub makes an error annotation "You cannot use a endToken
that is an empty string, the string 'pause-logging', or another workflow command. ..."; lci writes the `##[error]` line to the log
but makes no annotation (`internal/runner/output.go:924` uses `writeLine`, not `issue`). Seen in 15 jobs (`stop13`-`stop30`) of
fixture `qh-xjreg`, both OSes, run https://github.com/sankalphs/lci-difftest/actions/runs/49441623446. (2) A job output that
evaluates to an object or array (#235): GitHub makes two error annotations ("The template is not valid. ... A mapping was not
expected ..." and "Fail to evaluate job outputs"); lci fails the job with no annotation. Fixture `qh-xjreg` job `jobobj.yml/objsrc`,
same run, both OSes.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
