param(
  [string]$BridgeRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
)

$ErrorActionPreference = 'Stop'

$bridge = Join-Path $BridgeRoot 'feishu_bridge.py'
$reportDir = Join-Path $BridgeRoot '.bridge-reports'
$stdout = Join-Path $reportDir 'bridge.stdout.log'
$stderr = Join-Path $reportDir 'bridge.stderr.log'

if (-not (Test-Path -LiteralPath $bridge)) {
  throw "Cannot find feishu_bridge.py under $BridgeRoot"
}

New-Item -ItemType Directory -Force -Path $reportDir | Out-Null

$processes = Get-CimInstance Win32_Process |
  Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*feishu_bridge.py*' }

foreach ($process in $processes) {
  Stop-Process -Id $process.ProcessId -Force
}

Start-Sleep -Seconds 1

$started = Start-Process -FilePath 'python' `
  -ArgumentList @('-u', $bridge) `
  -WorkingDirectory $BridgeRoot `
  -WindowStyle Hidden `
  -RedirectStandardOutput $stdout `
  -RedirectStandardError $stderr `
  -PassThru

Write-Host "Bridge restarted. pid=$($started.Id)"
Write-Host "stdout: $stdout"
Write-Host "stderr: $stderr"
