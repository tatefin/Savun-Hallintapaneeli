# Asentaa Savun hallintapaneelin Windowsiin: virtuaaliympäristö, riippuvuudet ja
# pikakuvake Käynnistä-valikkoon. Aja projektin kansiossa PowerShellissä:
#   powershell -ExecutionPolicy Bypass -File asenna.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    if (Get-Command py -ErrorAction SilentlyContinue) { py -3 -m venv .venv }
    else { python -m venv .venv }
    if ($LASTEXITCODE -ne 0) { throw "Virtuaaliympäristön luonti epäonnistui. Onko Python 3.10+ asennettu?" }
}
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $python -m pip install -q --upgrade pip
& $python -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Riippuvuuksien asennus epäonnistui." }

$valikko = [Environment]::GetFolderPath("Programs")
$wsh = New-Object -ComObject WScript.Shell
$pikakuvake = $wsh.CreateShortcut((Join-Path $valikko "Savu Dashboard.lnk"))
$pikakuvake.TargetPath = Join-Path $PSScriptRoot ".venv\Scripts\pythonw.exe"
$pikakuvake.Arguments = "-m savupaneeli"
$pikakuvake.WorkingDirectory = $PSScriptRoot
$pikakuvake.Save()
Write-Host "Valmis. Savu Dashboard löytyy Käynnistä-valikosta."
