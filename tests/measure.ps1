param([switch]$Details)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$folder = New-Item -Type Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid().ToString()))
$original = $env:LOCALAPPDATA
try {
    $env:LOCALAPPDATA = $folder.FullName
    & .\.venv\Scripts\python.exe -m tests.samples
    if ($LASTEXITCODE) { throw 'Sample creation failed' }
    $clock = [Diagnostics.Stopwatch]::StartNew()
    $app = Start-Process -FilePath .\dist\DeskState\DeskState.exe -PassThru -WindowStyle Hidden
    do {
        Start-Sleep -Milliseconds 100
        $app.Refresh()
        if ($app.HasExited -or $clock.Elapsed.TotalSeconds -gt 30) { throw 'Startup failed' }
    } until ($app.MainWindowHandle -and $app.MainWindowTitle -eq 'DeskState')
    $startup = $clock.ElapsedMilliseconds
    Start-Sleep -Seconds 2
    $root = [System.Windows.Automation.AutomationElement]::FromHandle($app.MainWindowHandle)
    $controls = $root.FindAll([System.Windows.Automation.TreeScope]::Descendants,
                              [System.Windows.Automation.Condition]::TrueCondition)
    if ($Details) {
        $item = $controls | Where-Object {$_.Current.Name -like 'Development,*'} | Select-Object -First 1
        $item.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
        Start-Sleep -Seconds 4
    }
    Start-Sleep -Seconds 2
    $app.Refresh()
    $cpu = $app.TotalProcessorTime.TotalMilliseconds
    Start-Sleep -Seconds 5
    $app.Refresh()
    [pscustomobject]@{StartupMs=$startup; WorkingSetMiB=$app.WorkingSet64/1MB;
        CpuPercent=($app.TotalProcessorTime.TotalMilliseconds-$cpu)/50}
} finally {
    $env:LOCALAPPDATA = $original
    if ($app -and !$app.HasExited) {
        [void]$app.CloseMainWindow()
        [void]$app.WaitForExit(4000)
    }
    Write-Output "Sample files in $folder"
}
