param([ValidateRange(1, 65535)][int]$Port = 8001)
$ErrorActionPreference = 'Stop'

$backend = Join-Path $PSScriptRoot 'backend'
$python = Join-Path $backend '.venv/Scripts/python.exe'
$entry = Join-Path $PSScriptRoot 'admin/dist/index.html'

if (!(Test-Path -LiteralPath $python) -or !(Test-Path -LiteralPath $entry)) {
    throw '请先按 README 安装副本依赖并构建管理端。'
}

Push-Location -LiteralPath $backend
try {
    & $python -B -m scripts.admin_demo --serve-ui --port $Port
    $code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $code
