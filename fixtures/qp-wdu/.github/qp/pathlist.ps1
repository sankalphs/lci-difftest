# Windows: prints the first PATH entries that hold the workspace, with its
# forms replaced by WS (as is), LC (lower-case drive), FS (forward slashes).
$ws = $env:GITHUB_WORKSPACE
$lc = $ws.Substring(0, 1).ToLower() + $ws.Substring(1)
$fs = $ws.Replace('\', '/')
$out = foreach ($e in ($env:PATH -split ';' | Select-Object -First 14)) {
  $v = $e.Replace($ws, 'WS').Replace($lc, 'LC').Replace($fs, 'FS')
  if ($v -match 'WS|LC|FS') { $v }
}
Write-Output "DIFF::gp_path=$($out -join '|')"
