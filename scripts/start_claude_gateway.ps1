param(
  [string]$BridgeRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path,
  [int]$Port = 18787
)

$ErrorActionPreference = 'Stop'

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

$script = Join-Path $BridgeRoot 'scripts\claude_provider_gateway.py'
$reportDir = Join-Path $BridgeRoot '.bridge-reports'
$stdout = Join-Path $reportDir 'claude-gateway.stdout.log'
$stderr = Join-Path $reportDir 'claude-gateway.stderr.log'

if (-not (Test-Path -LiteralPath $script)) {
  throw "Cannot find $script"
}

New-Item -ItemType Directory -Force -Path $reportDir | Out-Null

$existing = Get-CimInstance Win32_Process |
  Where-Object { $_.Name -eq 'python.exe' -and $_.CommandLine -like '*claude_provider_gateway.py*' }

foreach ($process in $existing) {
  Stop-Process -Id $process.ProcessId -Force -ErrorAction SilentlyContinue
}

$env:CLAUDE_GATEWAY_PORT = [string]$Port
$started = Start-Process -FilePath 'python' `
  -ArgumentList @('-u', $script) `
  -WorkingDirectory $BridgeRoot `
  -WindowStyle Hidden `
  -RedirectStandardOutput $stdout `
  -RedirectStandardError $stderr `
  -PassThru

Write-Host "Claude provider gateway started. pid=$($started.Id)"
Write-Host "health: http://127.0.0.1:$Port/health"
Write-Host "stdout: $stdout"
Write-Host "stderr: $stderr"
