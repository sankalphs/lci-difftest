. "$PSScriptRoot/calc.ps1"
$got = Add-Two 2 2
Write-Output "DIFF::test_got=$got"
if ($got -ne 4) { Write-Error "Add-Two 2 2 = $got, want 4" }
