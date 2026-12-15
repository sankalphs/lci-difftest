# Writes path forms of the workspace and RUNNER_TEMP as step outputs.
# Prints only booleans and short names (no host paths).
$ws = $env:GITHUB_WORKSPACE
$rt = $env:RUNNER_TEMP
function Lcd([string]$p) { $p.Substring(0, 1).ToLower() + $p.Substring(1) }
$drv = $ws.Substring(0, 1)
$o = [ordered]@{
  lc   = (Lcd $ws)
  up   = $ws.ToUpper()
  fs   = $ws.Replace('\', '/')
  ext  = "\\?\$ws"
  unc  = "\\localhost\$drv`$" + $ws.Substring(2)
  leaf = (Split-Path $ws -Leaf)
  rlc  = (Lcd $rt)
  rfs  = $rt.Replace('\', '/')
  rext = "\\?\$rt"
}
$s83 = ''
if (Test-Path -LiteralPath (Join-Path $ws 'longdirectoryname1')) {
  $s83 = (cmd /c 'for %I in (longdirectoryname1) do @echo %~snxI' | Out-String).Trim()
}
$has83 = ($s83 -ne '') -and ($s83 -ne 'longdirectoryname1')
$uncok = Test-Path -LiteralPath (Join-Path $o.unc 't\a.txt')
$o.s83 = $s83
$o.has83 = "$has83"
$o.uncok = "$uncok"
foreach ($k in $o.Keys) { "$k=$($o[$k])" | Out-File -Append -Encoding utf8NoBOM $env:GITHUB_OUTPUT }
Write-Output "probe has83=$has83 s83=$s83 uncok=$uncok"
