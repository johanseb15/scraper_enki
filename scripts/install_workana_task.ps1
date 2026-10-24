param(
    [Parameter(Mandatory = $true)][string]$Config,
    [Parameter(Mandatory = $true)][string]$Output,
    [string]$TaskName = 'Vyntrava Enki Workana',
    [string]$DailyAt = '09:00'
)

$ErrorActionPreference = 'Stop'
$runner = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot 'run_workana.ps1')).Path
$configPath = (Resolve-Path -LiteralPath $Config).Path
$outputPath = [System.IO.Path]::GetFullPath($Output)
$time = [datetime]::ParseExact($DailyAt, 'HH:mm', [cultureinfo]::InvariantCulture)
$arguments = '-NoProfile -ExecutionPolicy Bypass -File "{0}" -Config "{1}" -Output "{2}"' -f $runner, $configPath, $outputPath
$action = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument $arguments
$trigger = New-ScheduledTaskTrigger -Daily -At $time
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    throw "Scheduled task already exists: $TaskName"
}
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Description 'Vyntrava / Enki: lectura comercial diaria'
Write-Output "Scheduled task installed: $TaskName"
