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

function Stop-ProcessTree {
  param([int]$ProcessId)

  $children = Get-CimInstance Win32_Process |
    Where-Object { $_.ParentProcessId -eq $ProcessId }

  foreach ($child in $children) {
    Stop-ProcessTree -ProcessId $child.ProcessId
  }

  Stop-Process -Id $ProcessId -Force -ErrorAction SilentlyContinue
}

$processes = Get-CimInstance Win32_Process |
  Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*feishu_bridge.py*' }

foreach ($process in $processes) {
  Stop-ProcessTree -ProcessId $process.ProcessId
}

Start-Sleep -Seconds 1

$started = Start-Process -FilePath 'python' `
  -ArgumentList @('-u', ('"{0}"' -f $bridge)) `
  -WorkingDirectory $BridgeRoot `
  -WindowStyle Hidden `
  -RedirectStandardOutput $stdout `
  -RedirectStandardError $stderr `
  -PassThru

Write-Host "Bridge restarted. pid=$($started.Id)"
Write-Host "stdout: $stdout"
Write-Host "stderr: $stderr"
