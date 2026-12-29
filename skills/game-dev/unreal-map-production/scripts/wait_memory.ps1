# Waits until enough memory (commit) is free before another editor starts, so that a big job is not killed half way because other programs run on the same PC.
#   powershell -ExecutionPolicy Bypass -File wait_memory.ps1 -NeedGB 25 -MaxMinutes 15      exit code 1 when it does not become free in time
param([double]$NeedGB = 25, [double]$MaxMinutes = 15)
$end = (Get-Date).AddMinutes($MaxMinutes); $good = 0
do {
    $free = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB
    if ($free -ge $NeedGB) { $good++ } else { $good = 0 }
    if ($good -ge 2) { break }
    Start-Sleep -Seconds 4
} while ((Get-Date) -lt $end)
'free {0:N1} GB, wanted {1:N1} GB' -f $free, $NeedGB
if ($good -lt 2) { exit 1 }
