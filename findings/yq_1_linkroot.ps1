# YQ finding 1: lci run from a path through a junction: hashFiles is '' and actions/cache misses.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File findings\yq_1_linkroot.ps1
$ErrorActionPreference = 'Stop'
$base = Join-Path $env:TEMP 'yq-lr'
if (Test-Path $base) { cmd /c rmdir /s /q "$base" }
New-Item -ItemType Directory -Path $base | Out-Null
$target = Join-Path $base 'target'
$link = Join-Path $base 'link'
git -c http.postBuffer=1048576 clone -q --branch fx/yq-min-linkroot https://github.com/sankalphs/lci-difftest.git $target
git -C $target branch --unset-upstream 2>$null
git -C $target update-ref -d refs/remotes/origin/fx/yq-min-linkroot
cmd /c mklink /J "$link" "$target" | Out-Null
foreach ($dir in @($target, $link)) {
    Push-Location $dir
    $out = lci run --json --os-policy strict --no-cache | ConvertFrom-Json
    Pop-Location
    $ld = $out.result.log_dir
    Write-Output "== cwd $dir  ok=$($out.ok)  log_dir=$ld"
    Get-ChildItem -Recurse -Filter *.log $ld | Select-String -Pattern '^DIFF::' | ForEach-Object { '   ' + $_.Line }
}
