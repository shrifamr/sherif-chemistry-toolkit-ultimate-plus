# Contributing

Thank you for improving the chemistry toolkit. This local contribution guide is prepared for review; no public contribution channel is configured.

## Before contributing

Confirm that the project owner has published a license and contributor terms before distributing or submitting work. The current checkout has no verified license or ownership record. Do not add private course material, credentials, API keys, or generated executables to a change.

## Engineering changes

- Keep calculation logic deterministic and local unless the owner approves a reviewed design change.
- Include the governing equation, units, assumptions, and a reputable source or derivation for scientific changes.
- Add a normal reference case, relevant boundary cases, and invalid-input behavior.
- Keep user data outside the project tree and make paths configurable.
- Preserve recovered bytecode and forensic artifacts unless the owner approves a recoverable migration.
- Update the user/developer documentation and `CHANGELOG.md` for behavior changes.

## Local checks

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m py_compile main.py sherif_chemistry_toolkit_ultimate_plus_visual_studio.py sherif_chemistry_toolkit\*.py
```

For the Windows executable, follow [Installation](docs/INSTALLATION.md). Include the actual command and outcome in the proposed change. Do not claim that an unrun check passed.

## Review expectations

Changes are reviewed for scientific validity, unit consistency, input validation, accessibility, privacy, maintainability, and documentation. A passing unit test is evidence for its tested case, not proof of every scientific use.
