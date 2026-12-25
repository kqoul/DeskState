$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
Set-Location $PSScriptRoot
& $python -m unittest discover
if ($LASTEXITCODE) { throw 'Tests failed' }
& $python -m PyInstaller --clean --noconfirm --onefile --windowed --name DeskState --hidden-import win32timezone --exclude-module PySide6.QtWebEngineCore deskstate\__main__.py
if ($LASTEXITCODE) { throw 'Build failed' }
Get-FileHash dist\DeskState.exe
