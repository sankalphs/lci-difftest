Same function, another trigger (differential tests, fixture `zg-min-exefixup` in sankalphs/lci-difftest): a custom `shell:` whose first word is `pwsh.exe`, `powershell.exe`, `cmd.exe` or a **path** to the program (`C:\Windows\System32\cmd.exe`, `C:\...\powershell.exe`, `/tmp/x/pwsh`) also gets the pwsh/cmd fix-ups in lci. The runner's `ScriptHandlerHelpers.FixUpScriptContents` switches on the first word exactly (`"cmd"`, `"powershell"`, `"pwsh"`, ordinal), so GitHub adds nothing for these.

```yaml
      - id: pwshexe
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: pwsh.exe -NoProfile -Command "Invoke-Expression (Get-Content -Raw -LiteralPath '{0}')"
        run: |
          Write-Output "DIFF::pwshexe_eap=$ErrorActionPreference"
          cmd /c exit 3
          Write-Output "DIFF::pwshexe_after=$LASTEXITCODE"
      - id: cmdexe
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: cmd.exe /D /C "copy /y {0} %RUNNER_TEMP%\zgx.cmd >nul & %RUNNER_TEMP%\zgx.cmd"
        run: |
          echo > "%RUNNER_TEMP%\st.txt"
          set /p S=<"%RUNNER_TEMP%\st.txt"
          echo DIFF::cmdexe_echo=%S%
```

- Expected (GitHub, https://github.com/sankalphs/lci-difftest/actions/runs/47708887378): `pwshexe_eap=Continue`, `pwshexe_after=3`, step `success`; `cmdexe_echo=ECHO is on.` and echoed commands in the log. Linux with `/tmp/zgpw/pwsh` (a link to pwsh): `Continue`, `success`.
- Actual (lci, Windows and Linux): `$ErrorActionPreference` is `Stop`, the step fails with exit code 3; cmd prints `ECHO is off.` and echoes nothing. https://github.com/sankalphs/lci-difftest/actions/runs/47708648412 (`zg-custom`) shows the first line of the script file: GitHub has the run text; lci has `$ErrorActionPreference = 'stop'` / `@echo off`.
- Cause: `internal/shell/script.go:50-51` `Script()` switches on `Program()` (`:12-15`: `path.Base`, `ToLower`, `TrimSuffix(".exe")`). Fix for both this and the case problem above: compare the exact first word of `shell:` with `cmd` / `pwsh` / `powershell`. A fix that only drops `ToLower` leaves the `.exe` / path case open. (The script extension is already right: Sathvikar01/lci#907.)
