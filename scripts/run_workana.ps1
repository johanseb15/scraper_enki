param(
    [Parameter(Mandatory = $true)][string]$Config,
    [Parameter(Mandatory = $true)][string]$Output,
    [string[]]$Source = @()
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw "Python 3.12 virtual environment missing: $python"
}
$arguments = @('-m', 'src.workana.cli', '--config', (Resolve-Path -LiteralPath $Config).Path, '--output', $Output)
foreach ($name in $Source) { $arguments += @('--source', $name) }
Push-Location $root
try {
    & $python @arguments
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
