# Makes one dir per GITHUB_PATH form, each with a qpsh<X>.cmd custom shell.
$ws = $env:GITHUB_WORKSPACE
$lc = $ws.Substring(0, 1).ToLower() + $ws.Substring(1)
$forms = [ordered]@{}
function Add-Form([string]$x, [string]$dir, [string]$entry) {
  $full = Join-Path $ws $dir
  New-Item -ItemType Directory -Force -Path $full | Out-Null
  Set-Content -Encoding ascii -LiteralPath (Join-Path $full "qpsh$x.cmd") -Value "@echo DIFF::gp_$x=ran"
  $forms[$x] = $entry
}
Add-Form 'A' 'gpa' ($ws.Replace('\', '/') + '/gpa')
Add-Form 'B' 'gpb' "$ws\gpb\"
Add-Form 'C' 'gp;c' "$ws\gp;c"
Add-Form 'D' 'gpd' "\\?\$ws\gpd"
Add-Form 'F' 'gpf' "$ws\\gpf"
Add-Form 'G' 'gpg' "$ws\gpg\."
Add-Form 'H' 'gph' "$ws\nope\..\gph"
Add-Form 'I' 'gpi' "$lc\gpi"
Add-Form 'J' 'gpj' "$ws\gpj "
Add-Form 'K' 'gpk' "$ws/gpk/"
Add-Form 'E' 'longgpathdir5' 'x'
$s83 = (cmd /c 'for %I in (longgpathdir5) do @echo %~snxI' | Out-String).Trim()
if ($s83 -ne 'longgpathdir5') { $forms['E'] = "$ws\$s83" } else { $forms.Remove('E') }
Write-Output "probe gp83=$s83"
foreach ($k in $forms.Keys) { $forms[$k] | Out-File -Append -Encoding utf8NoBOM $env:GITHUB_PATH }
