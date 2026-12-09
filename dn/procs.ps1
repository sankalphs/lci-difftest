# Lists dotnet/VBCSCompiler processes (pid, parent pid, start of the command line).
Get-CimInstance Win32_Process -Filter "Name='dotnet.exe' or Name='VBCSCompiler.exe'" | ForEach-Object {
    $c = [string]$_.CommandLine -replace '\s+', ' '
    '{0} {1} {2}' -f $_.ProcessId, $_.ParentProcessId, $c.Substring(0, [Math]::Min(200, $c.Length))
}
