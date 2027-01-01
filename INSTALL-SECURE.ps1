# Run as a standard user, from a reviewed checkout.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Do not install as administrator.'
}
if (-not (Test-Path -LiteralPath 'requirements-windows.lock' -PathType Leaf)) {
    throw 'Missing reviewed requirements-windows.lock from the matching qualification run.'
}
if (Test-Path -LiteralPath '.venv') {
    throw 'Existing .venv: use a clean checkout or remove it manually after review.'
}
py -3.12 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip --isolated install --index-url https://pypi.org/simple --require-hashes --only-binary=:all: -r requirements-windows.lock
if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed.' }
& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed.' }
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Tests failed.' }
Write-Host 'Installation checks passed. Configure DZ_STAR_PASSWORD before running STARSHIP.bat.'
