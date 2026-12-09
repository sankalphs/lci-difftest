param([string[]]$Names, [string]$Tag, [string]$User = 'ucuser')
# Prints DIFF::<tag>_<name>=<spelling>:<class>,... for every process variable
# whose name equals <name> without case. Short plain values are printed as is.
$all = [Environment]::GetEnvironmentVariables()
foreach ($n in $Names) {
  $hits = @($all.Keys | Where-Object { $_ -ieq $n } | Sort-Object -CaseSensitive)
  $parts = foreach ($k in $hits) {
    $v = [string]$all[$k]
    if ($v -ceq $User) { $c = 'user' }
    elseif ($v -eq '') { $c = 'empty' }
    elseif ($v -cmatch '^[A-Za-z0-9]{1,8}$') { $c = $v }
    else { $c = 'other' }
    "${k}:$c"
  }
  if ($hits.Count -eq 0) { $s = 'unset' } else { $s = $parts -join ',' }
  Write-Output ("DIFF::{0}_{1}={2}" -f $Tag, $n.ToLower(), $s)
}
