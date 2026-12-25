param([string]$Exe,[string]$Log)
$ErrorActionPreference='Stop'
$env:LOCALAPPDATA=Split-Path $Log
$env:DESKSTATE_TEST='1'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes

function Find-Control([string]$Name) {
    $condition=[System.Windows.Automation.PropertyCondition]::new(
        [System.Windows.Automation.AutomationElement]::NameProperty, $Name)
    for ($i=0;$i -lt 30;$i++) {
        $element=$root.FindFirst([System.Windows.Automation.TreeScope]::Descendants,$condition)
        if ($null -ne $element) { return $element }
        Start-Sleep -Milliseconds 150
    }
    throw "Could not find $Name"
}
function Invoke-Control([string]$Name) {
    $item=Find-Control $Name
    $item.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
    Start-Sleep -Milliseconds 700
    Add-Content $Log "Invoked $Name"
}

try {
    Set-Content $Log "Starting private desktop GUI test"
    $p=Start-Process $Exe -PassThru -WindowStyle Hidden
    for ($i=0;$i -lt 80;$i++) {
        Start-Sleep -Milliseconds 150
        $p.Refresh()
        if ($p.MainWindowHandle -and $p.MainWindowTitle -eq 'DeskState') {break}
    }
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($p.MainWindowHandle)
    Start-Sleep -Seconds 1
    Invoke-Control 'Capture workspace'
    $inputField=Find-Control 'Workspace name'
    $inputField.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern).SetValue("Fixture")
    Start-Sleep -Milliseconds 300
    Invoke-Control 'Save'
    $doc=Get-Content "$env:LOCALAPPDATA\DeskState\workspaces\*.json" -Raw | ConvertFrom-Json
    if ($doc.windows.Count -ne 1 -or $doc.windows[0].class -ne 'Static' -or $doc.name -ne 'Fixture') {
        throw "Unexpected capture. Refusing to restore."
    }
    Invoke-Control 'Restore'
    Start-Sleep -Seconds 1
    $history=(Get-ItemProperty 'HKCU:\Software\DeskState\DeskState\Tests').history | ConvertFrom-Json
    if ($history[0].id -ne $doc.id -or $history[0].rows[0][1] -notlike 'Success*') {throw "Restore failed"}
    Add-Content $Log "Fixture restored"
} catch {
    Add-Content $Log $_.Exception.Message
    exit 1
} finally {
    if ($p -and !$p.HasExited) { $p.CloseMainWindow(); $p.WaitForExit(3000) }
}
