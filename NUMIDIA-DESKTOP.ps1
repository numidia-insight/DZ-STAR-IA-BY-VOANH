$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Set-Location -LiteralPath $PSScriptRoot
$server = $null
try {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Lancer NUMIDIA sans droits administrateur.' }
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Installation locale requise.' }
    if (Get-NetTCPConnection -LocalPort 7891 -State Listen -ErrorAction SilentlyContinue) { throw 'Port 7891 deja utilise. Fermer le serveur existant.' }
    $form = New-Object Windows.Forms.Form
    $form.Text = 'NUMIDIA AI - Connexion locale'
    $form.ClientSize = New-Object Drawing.Size(440,180)
    $form.StartPosition = 'CenterScreen'
    $label = New-Object Windows.Forms.Label
    $label.Text = 'Mot de passe local (16 caracteres minimum)'
    $label.SetBounds(20,20,400,25)
    $password = New-Object Windows.Forms.TextBox
    $password.UseSystemPasswordChar = $true
    $password.SetBounds(20,55,400,25)
    $ok = New-Object Windows.Forms.Button
    $ok.Text = 'Demarrer NUMIDIA'
    $ok.SetBounds(20,100,190,35)
    $ok.DialogResult = [Windows.Forms.DialogResult]::OK
    $form.AcceptButton = $ok
    $form.Controls.AddRange(@($label,$password,$ok))
    if ($form.ShowDialog() -ne [Windows.Forms.DialogResult]::OK) { return }
    if ($password.Text.Length -lt 16) { throw 'Mot de passe trop court.' }
    $info = New-Object Diagnostics.ProcessStartInfo
    $info.FileName = $python
    $info.Arguments = '-m uvicorn server.main:app --host 127.0.0.1 --port 7891 --no-proxy-headers'
    $info.WorkingDirectory = $PSScriptRoot
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.EnvironmentVariables['DZ_STAR_PASSWORD'] = $password.Text
    $info.EnvironmentVariables['DZ_STAR_PROVIDER'] = 'ollama'
    $info.EnvironmentVariables['DZ_STAR_WEB_RESEARCH'] = '0'
    $password.Clear()
    $form.Dispose()
    $server = [Diagnostics.Process]::Start($info)
    $info.EnvironmentVariables.Remove('DZ_STAR_PASSWORD')
    $ready = $false
    for ($i=0; $i -lt 60; $i++) {
        if ($server.HasExited) { throw 'Le serveur local a quitte.' }
        $listener = Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 7891 -State Listen -ErrorAction SilentlyContinue
        if ($listener | Where-Object { $_.OwningProcess -eq $server.Id }) { $ready=$true; break }
        Start-Sleep -Milliseconds 500
    }
    if (!$ready) { throw 'Demarrage local non confirme.' }
    Start-Process 'http://127.0.0.1:7891/control'
    [void][Windows.Forms.MessageBox]::Show('NUMIDIA fonctionne. Cliquer sur OK pour arreter le serveur local.','NUMIDIA AI')
} catch {
    [void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'NUMIDIA AI - Erreur')
} finally {
    if ($null -ne $server -and !$server.HasExited) { $server.Kill(); $server.WaitForExit() }
    if ($null -ne $server) { $server.Dispose() }
}
