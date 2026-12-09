# Starts the host Git launcher with a lower-case "home" env key and no HOME; prints what bash sees.
$psi = [Diagnostics.ProcessStartInfo]::new('C:\Program Files\Git\bin\bash.exe')
$psi.ArgumentList.Add('--noprofile')
$psi.ArgumentList.Add('--norc')
$psi.ArgumentList.Add('-c')
$psi.ArgumentList.Add('h=$(cygpath -w "$HOME"); case "$h" in C:\\uu-lower) echo "HOME=from-home-key";; *) echo "HOME=other";; esac; env | grep -i "^home=" | sed "s/=.*//" | sort | paste -sd"|"')
$psi.UseShellExecute = $false
foreach ($k in @($psi.Environment.Keys)) { if ($k -ieq 'HOME') { $psi.Environment.Remove($k) | Out-Null } }
$psi.Environment['home'] = 'C:\uu-lower'
$p = [Diagnostics.Process]::Start($psi)
$p.WaitForExit()
