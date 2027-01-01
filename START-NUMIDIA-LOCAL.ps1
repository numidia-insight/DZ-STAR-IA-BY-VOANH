param(
    [string]$GeneralModel = 'qwen3:8b',
    [string]$ReasoningModel = '',
    [string]$WritingModel = '',
    [string]$ReviewModel = '',
    [string]$CodingModel = ''
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object Security.Principal.WindowsPrincipal($identity)
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Use a non-administrator account.' }
$models = @{GENERAL=$GeneralModel;REASONING=$ReasoningModel;WRITING=$WritingModel;REVIEW=$ReviewModel;CODING=$CodingModel}
foreach ($role in $models.Keys) {
    if (!$models[$role]) { $models[$role] = $GeneralModel }
    if ($models[$role] -notmatch '^[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,199}$') { throw 'Invalid model identifier.' }
}
$settings = @{DZ_STAR_PROVIDER='ollama';DZ_STAR_WEB_RESEARCH='0';DZ_STAR_LOCAL_MODEL=$GeneralModel}
foreach ($role in $models.Keys) { $settings["DZ_STAR_MODEL_$role"] = $models[$role] }
$previous = @{}
try {
    foreach ($key in $settings.Keys) {
        $previous[$key] = [Environment]::GetEnvironmentVariable($key,'Process')
        [Environment]::SetEnvironmentVariable($key,$settings[$key],'Process')
    }
    Write-Host 'Local dashboard: http://127.0.0.1:7891/control'
    & (Join-Path $PSScriptRoot 'START-SECURE.ps1')
} finally {
    foreach ($key in $previous.Keys) { [Environment]::SetEnvironmentVariable($key,$previous[$key],'Process') }
}
