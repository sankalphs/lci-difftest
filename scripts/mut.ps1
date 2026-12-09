param([string]$Key)
$f = $env:GITHUB_EVENT_PATH
$t = [IO.File]::ReadAllText($f)
$i = $t.IndexOf('{')
[IO.File]::WriteAllText($f, $t.Substring(0, $i + 1) + '"' + $Key + '":"yes",' + $t.Substring($i + 1))
