# Installation and Windows build

## Packaged Windows application

The v1.0.0 public Windows x64 release contains a single-file executable plus its third-party notices, license texts, and SHA-256 manifest. Download the ZIP from the [GitHub release](https://github.com/shrifamr/sherif-chemistry-toolkit-ultimate-plus/releases/tag/v1.0.0), extract it to a writable folder, and launch `SherifChemistryToolkitUltimatePlus.exe`. The executable is not signed. Verify the files against `SHA256SUMS.txt` before use or sharing.

## Run from source

Requirements: Windows 10/11 x64, Python **3.13.14 x64**, and a working Tcl/Tk installation. The app uses Tkinter and SymPy. No network access is required for normal calculations.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\main.py
```

The audited build script checks the Python patch version. If your interpreter differs from Python 3.13.14, install that runtime or change the pin only after rerunning verification and updating this document.

## Build the Windows executable

Run PowerShell from the project root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
Set-ExecutionPolicy -Scope Process Bypass
.\build_release.ps1
```

`build_release.ps1` runs unit tests, a hidden-window Tkinter page-navigation smoke check, and byte-compilation checks before packaging. It fails if they fail, if the interpreter is not the pinned version, or if the executable is missing/empty. It copies `THIRD_PARTY_NOTICES.md` and the collected `licenses` folder beside the executable and writes a SHA-256 manifest for the distribution contents. A successful build is not evidence of scientific certification or full validation of bytecode-only legacy behavior.

## Data and settings

The app does not install or bundle the student's `Level 2` course materials. Select their directory in the app's Settings page. The app stores only that path in its user settings file. Legacy calculation history is stored separately in the user's home directory.

## Troubleshooting

- **No window appears:** launch from PowerShell with `python .\main.py` to inspect startup errors, or check Windows Defender's protection history.
- **Course files are missing:** choose the directory that contains the expected subject folders; the app only lists its supported file extensions.
- **Calculator result differs from a laboratory result:** check units, sample basis, balance, standardization, activity, and assumptions in [Scientific Methods](SCIENTIFIC_METHODS.md).
- **Build dependency error:** use Python 3.13.14 x64 and install exactly from `requirements-build.txt` in a fresh virtual environment.
