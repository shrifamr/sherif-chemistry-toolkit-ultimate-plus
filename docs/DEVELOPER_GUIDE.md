# Developer guide

## Environment

Use Windows x64 and Python 3.13.14 x64 for the verified packaging path. The application uses Tkinter, SymPy, and the Python standard library. Runtime dependency versions are pinned in `requirements.txt`; PyInstaller and its build dependencies are pinned in `requirements-build.txt`.

## Source layout

- `main.py` and `sherif_chemistry_toolkit_ultimate_plus_visual_studio.py`: launch path.
- `sherif_chemistry_toolkit/`: application modules, editable calculators, settings, and preserved runtime bytecode.
- `tests/test_scientific_calculations.py`: stdlib `unittest` reference, invalid-input, boundary, parser, kinetics, and settings tests.
- `docs/`: audit, architecture, scientific methods, user/developer guidance, release process, and verification record.
- `recovered/`: preserved extraction/disassembly artifacts.

## Working on a calculator

1. Locate its `SPECIALTIES` declaration and `_calculate` branch in `specialty_workspaces.py`.
2. State the equation and units in the calculator help text and `docs/SCIENTIFIC_METHODS.md`.
3. Validate finite numbers, signs, ranges, and denominator conditions before calculation.
4. Add a normal reference case, relevant boundary cases, and invalid-input case in `tests/test_scientific_calculations.py`.
5. Keep output units and assumptions explicit. Never claim compliance with a standard test method unless that method was implemented and verified.
6. Run the test command from [Testing](TESTING.md).

The legacy chemistry core wraps preserved bytecode. Do not claim that a legacy calculation has been reconstructed from source unless its behavior is independently specified and tested.

## Settings and course files

`app_settings.py` writes JSON atomically to a per-user application-data directory. Tests can inject an alternate settings path to avoid changing real user settings. The resource browser uses a configurable root, restricts extensions, caps the scan, and resolves each selected path before opening it.

## Packaging

Use `requirements-build.txt` and `build_release.ps1`. The script checks the Python version, runs tests and `py_compile`, builds with the checked-in spec, and writes a hash manifest. Keep `SherifChemistryToolkitUltimatePlus.spec` tracked; do not add the previous blanket `*.spec` ignore rule again.

## Contribution and ownership

This local checkout has no Git metadata, verified author identity, or license. Do not publish, redistribute, or add a license until the project owner confirms rights to the source, recovered bytecode, icon, and bundled materials. See [Repository readiness](RELEASE_PROCESS.md).
