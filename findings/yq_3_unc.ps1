# YQ finding 3 (Windows): lci from a UNC path that git refuses (dubious ownership).
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File findings\yq_3_unc.ps1
$ErrorActionPreference = 'Continue'
$base = Join-Path $env:TEMP 'yq-unc'
if (Test-Path $base) { cmd /c rmdir /s /q "$base" }
New-Item -ItemType Directory -Path $base | Out-Null
$local = Join-Path $base 'r'
git -c http.postBuffer=1048576 clone -q --branch fx/yq-min-owner https://github.com/sankalphs/lci-difftest.git $local
git -C $local branch --unset-upstream 2>$null
git -C $local update-ref -d refs/remotes/origin/fx/yq-min-owner
# \\localhost\C$\... form of the same directory
$unc = '\\localhost\' + $local.Substring(0,1) + '$' + $local.Substring(2)
foreach ($dir in @($local, $unc)) {
    Write-Output "== cwd $dir"
    Push-Location $dir
    Write-Output ("git rev-parse HEAD: " + ((git rev-parse HEAD 2>&1 | Select-Object -First 1) -join ''))
    $plan = lci plan --json | ConvertFrom-Json
    Write-Output "plan: ok=$($plan.ok) git.sha='$($plan.result.git.sha)' git.branch='$($plan.result.git.branch)'"
    $run = lci run --json --os-policy strict --no-cache --parallel 1 | ConvertFrom-Json
    Write-Output "run: ok=$($run.ok) log_dir=$($run.result.log_dir)"
    if ($run.result.log_dir) {
        Get-ChildItem -Recurse -Filter *.log $run.result.log_dir | Select-String -Pattern '^(DIFF::|filtered_ran)' | ForEach-Object { '   ' + $_.Line }
    }
    $iso = lci run --json --os-policy strict --no-cache --parallel 1 --isolate --workflow plain.yml | ConvertFrom-Json
    Write-Output "run --isolate: ok=$($iso.ok) error=$($iso.error.code) $($iso.result.failures | ForEach-Object { $_.tail } | Select-Object -First 1)"
    $st = lci status --json | ConvertFrom-Json
    Write-Output "status: ok=$($st.ok) error=$($st.error.code) msg=$($st.error.message) hint=$($st.error.hint)"
    Pop-Location
}
