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

foreach ($scope in @('Machine', 'User')) {
  $vars = [Environment]::GetEnvironmentVariables($scope)
  foreach ($key in $vars.Keys) {
    if ([string]::Equals([string]$key, 'Path', [StringComparison]::OrdinalIgnoreCase)) {
      continue
    }
    if ($null -ne $vars[$key]) {
      Set-Item -Path ('Env:' + $key) -Value ([string]$vars[$key])
    }
  }
}

$machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
$pathParts = @($machinePath, $userPath, $env:Path) | Where-Object { $_ }
if ($pathParts.Count -gt 0) {
  $env:Path = ($pathParts -join ';')
}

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
