$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Set-Location -LiteralPath $PSScriptRoot
try {
    $identity=[Security.Principal.WindowsIdentity]::GetCurrent()
    $principal=New-Object Security.Principal.WindowsPrincipal($identity)
    if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Utiliser un compte standard.' }
    $form=New-Object Windows.Forms.Form
    $form.Text='NUMIDIA AI - Installation locale'
    $form.ClientSize=New-Object Drawing.Size(540,320)
    $form.StartPosition='CenterScreen'
    $status=New-Object Windows.Forms.TextBox
    $status.Multiline=$true
    $status.ReadOnly=$true
    $status.ScrollBars='Vertical'
    $status.SetBounds(20,20,500,220)
    $install=New-Object Windows.Forms.Button
    $install.Text='Installer hors ligne'
    $install.SetBounds(20,260,170,35)
    $launch=New-Object Windows.Forms.Button
    $launch.Text='Ouvrir NUMIDIA'
    $launch.SetBounds(200,260,150,35)
    $launch.Enabled=$false
    $form.Controls.AddRange(@($status,$install,$launch))
    $wheelhouse=Join-Path $PSScriptRoot 'wheelhouse'
    $lock=Join-Path $PSScriptRoot 'requirements-windows.lock'
    $py=Get-Command py.exe -ErrorAction SilentlyContinue
    $ready=($null -ne $py) -and (Test-Path -LiteralPath $wheelhouse -PathType Container) -and (Test-Path -LiteralPath $lock -PathType Leaf)
    $status.Text="Installation hors ligne uniquement.
Python launcher : $($null -ne $py)
Wheelhouse : $(Test-Path -LiteralPath $wheelhouse)
Lock : $(Test-Path -LiteralPath $lock)
Verifier la provenance et le SHA256 externe du paquet avant installation.
Ollama doit etre installe separement."
    $install.Enabled=$ready -and !(Test-Path -LiteralPath (Join-Path $PSScriptRoot '.venv'))
    $launch.Enabled=Test-Path -LiteralPath (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')
    $install.Add_Click({
        if ([Windows.Forms.MessageBox]::Show('Confirmez-vous avoir verifie le paquet et son empreinte externe ?','Verification','YesNo') -ne 'Yes') { return }
        $install.Enabled=$false
        $launch.Enabled=$false
        $status.AppendText("
Installation en cours...")
        $form.Refresh()
        try {
            & (Join-Path $PSScriptRoot 'INSTALL-OFFLINE.ps1') -Wheelhouse $wheelhouse
            & (Join-Path $PSScriptRoot 'CREATE-DESKTOP-SHORTCUT.ps1')
            $status.AppendText("
Installation terminee. Ollama reste requis.")
            $launch.Enabled=$true
        } catch { $status.AppendText("
Echec : "+$_.Exception.Message+"
Ne pas utiliser cet environnement incomplet.") }
    })
    $launch.Add_Click({
        $target=Join-Path $PSScriptRoot 'NUMIDIA-DESKTOP.ps1'
        Start-Process -FilePath (Join-Path $PSHOME 'powershell.exe') -ArgumentList ('-NoProfile -WindowStyle Hidden -File "'+$target+'"')
        $form.Close()
    })
    [void]$form.ShowDialog()
} catch { [void][Windows.Forms.MessageBox]::Show($_.Exception.Message,'NUMIDIA - Erreur') }
