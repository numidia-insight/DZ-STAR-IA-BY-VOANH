$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Run the reviewed installer first.' }
$secret = Read-Host 'Local admin password (at least 16 characters)' -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:DZ_STAR_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    if ($env:DZ_STAR_PASSWORD.Length -lt 16) { throw 'Password too short.' }
    & $python -m uvicorn server.main:app --host 127.0.0.1 --port 7891 --no-proxy-headers
    if ($LASTEXITCODE -ne 0) { throw 'Server failed.' }
} finally {
    Remove-Item Env:DZ_STAR_PASSWORD -ErrorAction SilentlyContinue
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    $secret.Dispose()
}
