$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
try {
    $target=Join-Path $PSScriptRoot 'NUMIDIA-DESKTOP.ps1'
    if (!(Test-Path -LiteralPath $target -PathType Leaf)) { throw 'Lanceur absent.' }
    $desktop=[Environment]::GetFolderPath('DesktopDirectory')
    $path=Join-Path $desktop 'NUMIDIA AI.lnk'
    if (Test-Path -LiteralPath $path) { throw 'Raccourci deja present. Supprimer manuellement pour le remplacer.' }
    $shell=New-Object -ComObject WScript.Shell
    $shortcut=$shell.CreateShortcut($path)
    $shortcut.TargetPath=Join-Path $PSHOME 'powershell.exe'
    $shortcut.Arguments='-NoProfile -WindowStyle Hidden -File "'+$target+'"'
    $shortcut.WorkingDirectory=$PSScriptRoot
    $shortcut.Description='NUMIDIA AI - Assistant local'
    $shortcut.Save()
    [void][Windows.Forms.MessageBox]::Show('Raccourci cree sur le bureau.','NUMIDIA AI')
} catch { [void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'NUMIDIA AI - Erreur') }
