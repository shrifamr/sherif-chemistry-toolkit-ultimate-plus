param([string]$PythonPath)

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if ($PythonPath) {
    if (-not (Test-Path -LiteralPath $PythonPath)) { throw "PythonPath does not exist: $PythonPath" }
    $python = (Resolve-Path -LiteralPath $PythonPath).Path
} elseif (Test-Path '.\.venv\Scripts\python.exe') {
    $python = (Resolve-Path '.\.venv\Scripts\python.exe').Path
} else {
    $python = 'python'
}

$pythonVersion = (& $python -c 'import platform; print(platform.python_version())').Trim()
if ($LASTEXITCODE -ne 0 -or $pythonVersion -ne '3.13.14') {
    throw "Use the pinned Python 3.13.14 runtime. Detected: $pythonVersion"
}
$pythonBits = (& $python -c "import struct; print(struct.calcsize('P') * 8)").Trim()
if ($LASTEXITCODE -ne 0 -or $pythonBits -ne '64') {
    throw "A 64-bit Python runtime is required. Detected: $pythonBits-bit"
}

$existingExe = Join-Path $root 'dist\SherifChemistryToolkitUltimatePlus.exe'
if (Test-Path -LiteralPath $existingExe) {
    $preserveDirectory = Join-Path $root 'recovered\preserved\pre-build'
    New-Item -ItemType Directory -Path $preserveDirectory -Force | Out-Null
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $preservedExe = Join-Path $preserveDirectory "$stamp-SherifChemistryToolkitUltimatePlus.exe"
    Copy-Item -LiteralPath $existingExe -Destination $preservedExe
    Write-Host "Preserved previous executable at $preservedExe"
}

& $python -m pip install --disable-pip-version-check --upgrade 'pip==26.3'
if ($LASTEXITCODE -ne 0) { throw 'Could not install the pinned pip version.' }

& $python -m pip install --disable-pip-version-check -r '.\requirements-build.txt'
if ($LASTEXITCODE -ne 0) { throw 'Python dependency installation failed.' }

& $python -m pip check
if ($LASTEXITCODE -ne 0) { throw 'Installed package requirements are inconsistent.' }
$pyInstallerVersion = (& $python -c 'import PyInstaller; print(PyInstaller.__version__)').Trim()
if ($LASTEXITCODE -ne 0 -or [version]$pyInstallerVersion -lt [version]'6.22.1') {
    throw "PyInstaller 6.22.1 or newer is required for the one-file bootloader security fix. Detected: $pyInstallerVersion"
}

& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Scientific and unit tests failed; build was stopped.' }

& $python tests\gui_smoke.py
if ($LASTEXITCODE -ne 0) { throw 'Tkinter GUI smoke check failed; build was stopped.' }

& $python -c "from pathlib import Path; import py_compile; files=[Path('main.py'), Path('sherif_chemistry_toolkit_ultimate_plus_visual_studio.py'), *Path('sherif_chemistry_toolkit').glob('*.py')]; [py_compile.compile(str(path), doraise=True) for path in files]"
if ($LASTEXITCODE -ne 0) { throw 'Python byte-compilation checks failed; build was stopped.' }

& $python -m PyInstaller --noconfirm --clean '.\SherifChemistryToolkitUltimatePlus.spec'
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed. Check the output above.' }

$builtExe = Join-Path $root 'dist\SherifChemistryToolkitUltimatePlus.exe'
if (-not (Test-Path -LiteralPath $builtExe) -or (Get-Item -LiteralPath $builtExe).Length -le 0) {
    throw 'PyInstaller did not produce a nonempty Windows executable.'
}
$packagedSmoke = Join-Path $root 'tests\packaged_close_smoke.ps1'
& powershell.exe -NoProfile -ExecutionPolicy Bypass -File $packagedSmoke -ExecutablePath $builtExe
if ($LASTEXITCODE -ne 0) { throw 'Packaged executable startup/close smoke check failed.' }

$distributionRoot = Join-Path $root 'dist'
$noticeSource = Join-Path $root 'docs\THIRD_PARTY_NOTICES.md'
$noticeDestination = Join-Path $distributionRoot 'THIRD_PARTY_NOTICES.md'
Copy-Item -LiteralPath $noticeSource -Destination $noticeDestination -Force
$licenseSource = Join-Path $root 'licenses'
$licenseDestination = Join-Path $distributionRoot 'licenses'
if (Test-Path -LiteralPath $licenseDestination) {
    $preserveDirectory = Join-Path $root 'recovered\preserved\pre-build'
    New-Item -ItemType Directory -Path $preserveDirectory -Force | Out-Null
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $preservedLicenses = Join-Path $preserveDirectory "$stamp-dist-licenses"
    Move-Item -LiteralPath $licenseDestination -Destination $preservedLicenses
    Write-Host "Preserved previous distribution licenses at $preservedLicenses"
}
New-Item -ItemType Directory -Path $licenseDestination -Force | Out-Null
foreach ($licenseFile in Get-ChildItem -LiteralPath $licenseSource -File) {
    if ($licenseFile.Name -eq 'PyInstaller-6.19.0-COPYING.txt') { continue }
    if ($licenseFile.Name -eq 'PyInstaller_Community_Hooks-2026.3-LICENSE') { continue }
    Copy-Item -LiteralPath $licenseFile.FullName -Destination $licenseDestination -Force
}

$distributionFiles = @($builtExe, $noticeDestination) + @(Get-ChildItem -LiteralPath $licenseDestination -File | Select-Object -ExpandProperty FullName)
$hashLines = foreach ($file in $distributionFiles) {
    $relative = if ($file -eq $builtExe) {
        'SherifChemistryToolkitUltimatePlus.exe'
    } elseif ($file -eq $noticeDestination) {
        'THIRD_PARTY_NOTICES.md'
    } else {
        'licenses\' + [System.IO.Path]::GetFileName($file)
    }
    $fileHash = (Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash.ToLowerInvariant()
    "$fileHash  $relative"
}
$manifest = Join-Path $distributionRoot 'SHA256SUMS.txt'
[System.IO.File]::WriteAllLines($manifest, [string[]]@($hashLines), [System.Text.Encoding]::ASCII)
$exeHash = (Get-FileHash -LiteralPath $builtExe -Algorithm SHA256).Hash.ToLowerInvariant()
Write-Host "Build verified: $builtExe"
Write-Host "SHA-256: $exeHash"
Write-Host "Distribution notices and hashes: $manifest"
