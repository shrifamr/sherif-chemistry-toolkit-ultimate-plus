param([Parameter(Mandatory = $true)][string]$ExecutablePath)

$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class PackagedSmokeWindow {
    [DllImport("user32.dll")]
    public static extern bool IsWindowVisible(IntPtr handle);
}
'@
$exe = (Resolve-Path -LiteralPath $ExecutablePath).Path
$started = Get-Date
$parent = Start-Process -FilePath $exe -PassThru
$deadline = [DateTime]::UtcNow.AddSeconds(60)
$window = $null

while ([DateTime]::UtcNow -lt $deadline) {
    $instances = @(Get-Process -ErrorAction SilentlyContinue | Where-Object {
        $_.Path -eq $exe -and $_.StartTime -ge $started.AddSeconds(-2)
    })
    $failure = $instances | Where-Object { $_.MainWindowTitle -match '^Unhandled exception in script$' } | Select-Object -First 1
    if ($failure) {
        $title = $failure.MainWindowTitle
        [void]$failure.CloseMainWindow()
        throw "Packaged application raised an exception during startup: $title"
    }
    $window = $instances | Where-Object {
        $_.MainWindowTitle -eq 'Sherif Chemistry Toolkit Ultimate Plus' -and
        $_.MainWindowHandle -ne [IntPtr]::Zero -and
        [PackagedSmokeWindow]::IsWindowVisible($_.MainWindowHandle)
    } | Select-Object -First 1
    if ($window) { break }
    Start-Sleep -Milliseconds 50
}

if (-not $window) { throw 'Timed out waiting for the packaged application window.' }
Start-Sleep -Milliseconds 600
$window.Refresh()
if ($window.MainWindowTitle -match '^Unhandled exception in script$') {
    throw 'Packaged application raised an exception after showing its window.'
}
$windowId = $window.Id
if (-not $window.CloseMainWindow()) { throw "Windows did not accept a close request for GUI process $windowId." }

$closeDeadline = [DateTime]::UtcNow.AddSeconds(10)
while ([DateTime]::UtcNow -lt $closeDeadline) {
    $window.Refresh()
    if ($window.HasExited) { break }
    if ($window.MainWindowTitle -match '^Unhandled exception in script$') {
        $title = $window.MainWindowTitle
        [void]$window.CloseMainWindow()
        throw "Packaged application raised an exception while closing: $title"
    }
    Start-Sleep -Milliseconds 50
}

$window.Refresh()
if (-not $window.HasExited) { throw "GUI process $windowId did not exit after the close request." }
$parent.Refresh()
if (-not $parent.HasExited) { [void]$parent.WaitForExit(5000) }
Write-Host "Packaged application opened and closed cleanly (GUI process $windowId)."
