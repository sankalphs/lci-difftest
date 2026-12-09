# TO (Windows): #380 junction cwd and #382 UNC cwd (dubious ownership), lci MAIN build, private state.
# Copies of yq_1_linkroot.ps1 and yq_3_unc.ps1 with D:\to-scratch dirs.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File findings\to_yq.ps1 [lci.exe]
param([string]$lci = (Join-Path $env:TEMP 'to-bin\lci.exe'))
$ErrorActionPreference = 'Continue'
$env:LCI_STATE_DIR = 'D:\to-scratch\to-state\yq-state'
$env:LCI_ACTIONS_DIR = 'D:\to-scratch\to-state\yq-actions'
$env:LCI_TOOL_CACHE = 'D:\to-scratch\to-state\tools'
$env:TEMP = 'D:\to-scratch\to-tmp'; $env:TMP = $env:TEMP
New-Item -ItemType Directory -Force -Path $env:LCI_STATE_DIR, $env:LCI_ACTIONS_DIR, $env:TEMP | Out-Null
$env:GIT_CONFIG_COUNT = '1'; $env:GIT_CONFIG_KEY_0 = 'http.postBuffer'; $env:GIT_CONFIG_VALUE_0 = '1048576'
& $lci version
function Clone($branch, $dir) {
    git clone -q --branch $branch https://github.com/sankalphs/lci-difftest.git $dir
    git -C $dir branch --unset-upstream 2>$null
    git -C $dir update-ref -d "refs/remotes/origin/$branch"
}
Write-Output '##### #380 junction cwd'
$base = 'D:\to-scratch\yq-lr'
if (Test-Path $base) { cmd /c rmdir /s /q "$base" }
New-Item -ItemType Directory -Path $base | Out-Null
$target = Join-Path $base 'target'; $link = Join-Path $base 'link'
Clone 'fx/yq-min-linkroot' $target
cmd /c mklink /J "$link" "$target" | Out-Null
foreach ($dir in @($target, $link)) {
    Push-Location $dir
    $out = & $lci run --json --os-policy strict --no-cache | ConvertFrom-Json
    Pop-Location
    $ld = $out.result.log_dir
    Write-Output "== cwd $dir  ok=$($out.ok) warnings=$($out.result.warnings -join ' | ')"
    Get-ChildItem -Recurse -Filter *.log $ld | Select-String -Pattern '^DIFF::' | ForEach-Object { '   ' + $_.Line }
}
cmd /c rmdir "$link"
cmd /c rmdir /s /q "$base"
Write-Output '##### #382 UNC cwd'
$base = 'D:\to-scratch\yq-unc'
if (Test-Path $base) { cmd /c rmdir /s /q "$base" }
New-Item -ItemType Directory -Path $base | Out-Null
$local = Join-Path $base 'r'
Clone 'fx/yq-min-owner' $local
$unc = '\\localhost\' + $local.Substring(0,1) + '$' + $local.Substring(2)
foreach ($dir in @($local, $unc)) {
    Write-Output "== cwd $dir"
    Push-Location $dir
    Write-Output ("git rev-parse HEAD: " + ((git rev-parse HEAD 2>&1 | Select-Object -First 1) -join ''))
    $plan = & $lci plan --json | ConvertFrom-Json
    Write-Output "plan: ok=$($plan.ok) error=$($plan.error.code) msg=$($plan.error.message) git.sha='$($plan.result.git.sha)'"
    $run = & $lci run --json --os-policy strict --no-cache --parallel 1 | ConvertFrom-Json
    Write-Output "run: ok=$($run.ok) error=$($run.error.code) msg=$($run.error.message)"
    if ($run.result.log_dir) {
        Get-ChildItem -Recurse -Filter *.log $run.result.log_dir | Select-String -Pattern '^(DIFF::|filtered_ran)' | ForEach-Object { '   ' + $_.Line }
    }
    $iso = & $lci run --json --os-policy strict --no-cache --parallel 1 --isolate --workflow plain.yml | ConvertFrom-Json
    Write-Output "run --isolate: ok=$($iso.ok) error=$($iso.error.code) msg=$($iso.error.message)"
    $st = & $lci status --json | ConvertFrom-Json
    Write-Output "status: ok=$($st.ok) error=$($st.error.code) msg=$($st.error.message)"
    Pop-Location
}
cmd /c rmdir /s /q "$base"
Write-Output '##### done'
