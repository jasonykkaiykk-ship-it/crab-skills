# uia_probe.ps1 — worked-example prototype: UIA grounding + readback (fixes B4/B5)
# From the OWACT OpenClaw-Windows session. Reuse the pattern for any Win32/UIA target.
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$root = [System.Windows.Automation.AutomationElement]::RootElement
$scope = [System.Windows.Automation.TreeScope]::Descendants

function Find-ByType($typeName) {
    $cond = New-Object System.Windows.Automation.PropertyCondition(
        [System.Windows.Automation.AutomationElement]::ControlTypeProperty,
        [System.Windows.Automation.ControlType]::$typeName)
    return $root.FindAll($scope, $cond)
}

# B4: locate an Edit control via UIA tree -> deterministic bbox (no OCR)
$edit = (Find-ByType Edit) | Select-Object -First 1
if ($edit) {
    $b = $edit.Current.BoundingRectangle
    [PSCustomObject]@{ x=[int]$b.X; y=[int]$b.Y; width=[int]$b.Width; height=[int]$b.Height;
        name=$edit.Current.Name; type=$edit.Current.ControlType.ProgrammaticName } |
        ConvertTo-Json -Compress | Out-File screen_grounding.json -Encoding utf8
}

# B3 + B5: launch, poll MainWindowHandle ready, type, then UIA readback
Start-Process notepad -PassThru | Out-Null
$ready = $null
for ($i=0; $i -lt 25; $i++) {
    $ready = Get-Process notepad -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowHandle -ne 0 }
    if ($ready) { break }
    Start-Sleep -Milliseconds 200
}
$expected = "OWACT_UIA_OK"
(New-Object -ComObject wscript.shell).AppActivate($ready.MainWindowTitle) | Out-Null
Start-Sleep -Milliseconds 300
[System.Windows.Forms.SendKeys]::SendWait($expected)
Start-Sleep -Milliseconds 300
$readback = $null
try { $readback = ($edit.GetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern)).Current.Value }
catch { try { $readback = ($edit.GetCurrentPattern([System.Windows.Automation.TextPattern]::Pattern)).DocumentRange.GetText(-1) } catch {} }
[PSCustomObject]@{ expected=$expected; readback=$readback; match=($readback -eq $expected) } |
    ConvertTo-Json -Compress | Out-File b5_readback.json -Encoding utf8
Get-Process notepad | Stop-Process -Force
