param([switch]$DebugUI)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m unittest discover
if ($LASTEXITCODE) { throw 'Tests failed' }
& $python -m PyInstaller --onedir --console --noconfirm --name Engine --hidden-import win32timezone deskstate\worker.py
if ($LASTEXITCODE) { throw 'Engine packaging failed' }
if ($DebugUI) {
    dotnet build src/DeskState -c Debug
    if ($LASTEXITCODE) { throw 'Debug build failed' }
    $output = 'src\DeskState\bin\Debug\net10.0-windows10.0.26100.0\win-x64'
} else {
    $output = 'dist\DeskState'
    dotnet publish src/DeskState -c Release -r win-x64 --self-contained true -o $output
    if ($LASTEXITCODE) { throw 'WinUI publish failed' }
    foreach ($file in 'App.xbf','MainWindow.xbf','Views\Editor.xbf','Views\WindowList.xbf','DeskState.pri') {
        if (!(Test-Path "$output\$file")) { throw "Missing WinUI resource $file" }
    }
}
New-Item -Type Directory -Path "$output\Engine" -Force | Out-Null
Copy-Item 'dist\Engine\*' "$output\Engine" -Recurse -Force
if ($DebugUI) {
    & $python -m tests.desktop_test "$output\DeskState.exe"
    if ($LASTEXITCODE) { throw 'Desktop test failed' }
} else {
    Compress-Archive -Path $output -DestinationPath dist\DeskState-win-x64.zip -Force
    Get-FileHash dist\DeskState-win-x64.zip
}
