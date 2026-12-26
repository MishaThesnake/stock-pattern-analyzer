# Creates the Windows task "Falcon Peak monitor" (every 15 minutes, as you, only while you are signed in). Needs administrator approval once.
# It runs monitor.py, which sends research alerts and never places trades. Remove it with: Unregister-ScheduledTask 'Falcon Peak monitor'
$ErrorActionPreference = 'Stop'; $name = 'Falcon Peak monitor'; $root = $PSScriptRoot; $log = "$root\data\monitor.log"
try {
    $py = "$env:USERPROFILE\.cache\falcon-venv\Scripts\pythonw.exe"
    foreach ($f in $py, "$root\monitor.py") { if (-not (Test-Path $f)) { throw "Missing: $f" } }
    $a = New-ScheduledTaskAction -Execute $py -Argument '-W ignore monitor.py' -WorkingDirectory $root
    $t = New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 15)
    $s = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 12) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    $p = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
    Register-ScheduledTask -TaskName $name -Action $a -Trigger $t -Settings $s -Principal $p -Force -Description 'Falcon Peak research alerts every 15 minutes. Never places trades.' | Out-Null
    $old = if (Test-Path $log) { (Get-Content $log -Tail 1) } else { '' }; Start-ScheduledTask $name; Write-Host 'Installed. Running it once to check, this can take 3 minutes...'
    $end = (Get-Date).AddMinutes(5); do { Start-Sleep 3; $new = if (Test-Path $log) { (Get-Content $log -Tail 1) } else { '' } } while ($new -eq $old -and (Get-Date) -lt $end)
    if ($new -ne $old -and $new -match 'pass done') { Write-Host "WORKING: $new" -ForegroundColor Green } else { Write-Host "NOT WORKING: the task did not finish a pass. Result code $((Get-ScheduledTaskInfo $name).LastTaskResult)" -ForegroundColor Red }
} catch { Write-Host "FAILED: $_" -ForegroundColor Red }
Read-Host 'Press Enter to close'
