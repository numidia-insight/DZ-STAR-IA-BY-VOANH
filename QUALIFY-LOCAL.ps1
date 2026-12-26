param(
    [Parameter(Mandatory=$true)][string]$ReportPath,
    [string]$GeneralModel='qwen3:8b',
    [string]$ReasoningModel='',
    [string]$WritingModel='',
    [string]$ReviewModel='',
    [string]$CodingModel=''
)
$ErrorActionPreference='Stop'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use a standard user account.' }
$destination=[IO.Path]::GetFullPath($ReportPath)
if (Test-Path -LiteralPath $destination) { throw 'Report already exists.' }
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Install reviewed offline dependencies first.' }
$models=@{GENERAL=$GeneralModel;REASONING=$ReasoningModel;WRITING=$WritingModel;REVIEW=$ReviewModel;CODING=$CodingModel}
$settings=@{DZ_STAR_PROVIDER='ollama';DZ_STAR_WEB_RESEARCH='0';DZ_STAR_LOCAL_MODEL=$GeneralModel;PYTHONIOENCODING='utf-8';PYTHONUTF8='1'}
foreach ($role in $models.Keys) {
    $model=$models[$role]
    if (!$model) { $model=$GeneralModel }
    if ($model -notmatch '^[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,199}$') { throw 'Invalid model identifier.' }
    $settings["DZ_STAR_MODEL_$role"]=$model
}
$previous=@{}
Push-Location -LiteralPath $PSScriptRoot
try {
    foreach ($key in $settings.Keys) {
        $previous[$key]=[Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$settings[$key],'Process')
    }
    $raw=(& $python -m server.qualification | Out-String)
    $code=$LASTEXITCODE
    $result=$raw | ConvertFrom-Json
    $report=[ordered]@{
        timestampUtc=[DateTime]::UtcNow.ToString('o')
        os=(Get-CimInstance Win32_OperatingSystem).Caption
        cpu=@(Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors)
        ramGiB=[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)
        gpu=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion)
        qualification=$result
        exitCode=$code
    }
    $bytes=[Text.Encoding]::UTF8.GetBytes(($report | ConvertTo-Json -Depth 12))
    $stream=[IO.File]::Open($destination,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try { $stream.Write($bytes,0,$bytes.Length) } finally { $stream.Dispose() }
    Write-Host "Report: $destination"
    if ($code -ne 0) { throw 'Local qualification failed; review report.' }
} finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key,$previous[$key],'Process') }
    Pop-Location
}
