$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$os = Get-CimInstance Win32_OperatingSystem
$computer = Get-CimInstance Win32_ComputerSystem
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
$report = [ordered]@{
    OS = $os.Caption
    RAMGiB = [math]::Round($computer.TotalPhysicalMemory / 1GB, 1)
    Administrator = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    PythonLauncher = [bool](Get-Command py -ErrorAction SilentlyContinue)
    VirtualEnvironment = (Test-Path -LiteralPath $python -PathType Leaf)
    ReviewedLockPresent = (Test-Path -LiteralPath 'requirements-windows.lock' -PathType Leaf)
    LocalServerPort = 7891
    LocalModelPort = 11434
}
$report | ConvertTo-Json
if ($report.VirtualEnvironment) {
    & $python -m server.doctor
    if ($LASTEXITCODE -ne 0) { throw 'Diagnostic failed' }
}
