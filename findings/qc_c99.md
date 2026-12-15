Checked on main 138b83f2: Two runner-made error annotations of a step whose shell cannot start still
differ, both OSes (fixture `qc-err1`, job `err`, run https://github.com/sankalphs/lci-difftest/actions/runs/49437955801;
step outcomes match, `failure` with `continue-on-error`). (a) `shell: bash -e` (program found, no `{0}`): GitHub
makes the annotation `Invalid shell option. Shell must be a valid built-in (bash, sh, cmd, powershell, pwsh) or a
format string containing '{0}'`; lci makes no annotation for that step (ed78ba36 covers only "command not found").
(b) An absolute program path that does not exist (`shell: /qc/nosuch {0}` on Linux, `shell: C:\qc\nosuch.exe {0}`
on Windows): GitHub `Second path fragment must not be a drive or UNC name. (Parameter 'expression')` (the
runner's `File.Exists` is false, so it passes the rooted path to `EnumerateFiles` as a pattern, which throws);
lci `/qc/nosuch: command not found` / `C:\qc\nosuch.exe: command not found`. These match GitHub's text:
`qc-nosuch {0}` and `qc-nosuch` (no `{0}`, not found) both `qc-nosuch: command not found`; on Linux `shell: cmd`
`cmd: command not found` and `shell: powershell` `powershell: command not found`.

Found by differential testing (lci on Windows 11 and WSL Ubuntu 26.04 against GitHub-hosted runners); fixtures are branches `fx/<fixture>` of sankalphs/lci-difftest.
