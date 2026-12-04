# Dot-source from the project root: . .\scripts\e2-env.ps1
$e2Root = Split-Path -Parent $PSScriptRoot
$e2EnvPath = Join-Path $e2Root '.env.e2'
if (-not (Test-Path -LiteralPath $e2EnvPath)) {
    $e2Password = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
    @('PGHOST=127.0.0.1', 'PGPORT=55432', 'PGUSER=enterpriseiq', 'PGDATABASE=enterpriseiq', "DBT_ENV_SECRET_PG_PASSWORD=$e2Password") | Set-Content -LiteralPath $e2EnvPath -Encoding utf8
    Remove-Variable e2Password
}
foreach ($e2Line in Get-Content -LiteralPath $e2EnvPath) {
    if ($e2Line -match '^([A-Z_]+)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2], 'Process')
    }
}
$env:DBT_SEND_ANONYMOUS_USAGE_STATS = 'false'
Write-Host 'Loaded local E2 environment; credentials are hidden.'
