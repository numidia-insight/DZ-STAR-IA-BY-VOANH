param([Parameter(Mandatory=$true)][string]$Wheelhouse)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use a non-administrator account.' }
$w = (Resolve-Path -LiteralPath $Wheelhouse).Path
if (!(Test-Path -LiteralPath $w -PathType Container)) { throw 'Wheelhouse missing.' }
if (!(Test-Path -LiteralPath 'requirements-windows.lock' -PathType Leaf)) { throw 'Reviewed hash lock missing.' }
if (Select-String -LiteralPath 'requirements-windows.lock' -Pattern '(?i)(https?://|ftp://|git\+|--index-url|--extra-index-url|--find-links|^\s*-(r|c)\s|^\s*--(requirement|constraint))' -Quiet) { throw 'Remote or nested dependency references are not allowed in offline lock.' }
if (Test-Path -LiteralPath '.venv') { throw 'Existing environment: use a clean project directory.' }
py -3.12 -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'venv failed' }
& .venv/Scripts/python.exe -m pip --isolated install --no-index --find-links $w --require-hashes '--only-binary=:all:' -r requirements-windows.lock
if ($LASTEXITCODE -ne 0) { throw 'Offline install failed' }
& .venv/Scripts/python.exe -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Dependency check failed' }
& .venv/Scripts/python.exe -m unittest discover -s tests
if ($LASTEXITCODE -ne 0) { throw 'Tests failed' }
