# Testing and verification

## Automated tests

Run from the project root on Python 3.13.14:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The scientific suite verifies all 38 editable specialty calculators against reference output/units, rejects invalid input for each calculator, exercises boundary cases, checks 118 element records and supported formula syntax, and covers representative legacy balance/redox/electrochemistry and kinetics cases. Settings tests use a temporary directory. Additional checks reject non-finite kinetics values and oversized simulation requests.

For branch coverage of the editable calculation/data modules, install the test extra and run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m coverage run --branch --source='sherif_chemistry_toolkit.specialty_workspaces,sherif_chemistry_toolkit.formula_parser,sherif_chemistry_toolkit.periodic_table_data,sherif_chemistry_toolkit.app_settings,sherif_chemistry_toolkit.kinetics,sherif_chemistry_toolkit.chemistry_core' -m unittest discover -s tests
.\.venv\Scripts\python.exe -m coverage report -m
```

Latest recorded result: **20 test methods passed; 70% statement/branch-inclusive coverage** across the six selected editable modules (1,160 statements and 464 branches measured). Per-file results were: `app_settings.py` 73%, `chemistry_core.py` wrapper 67%, `formula_parser.py` 85%, `kinetics.py` 85%, `periodic_table_data.py` 100%, and `specialty_workspaces.py` 57%. The specialty module includes Tkinter presentation code that these unit tests do not exercise. The report excludes GUI modules and bytecode-only source, so 70% is not whole-application coverage. Re-run after every code change. Coverage is not a substitute for scientific review.

## Static checks

```powershell
.\.venv\Scripts\python.exe -m py_compile main.py sherif_chemistry_toolkit_ultimate_plus_visual_studio.py sherif_chemistry_toolkit\*.py
.\.venv\Scripts\python.exe -m pip check
```

The build script runs unit tests and byte-compilation checks before PyInstaller. After packaging, it also launches the built executable, waits for its actual GUI child process, requests an immediate close, and fails if an exception dialog appears or the GUI process remains open. This automated check complements, but does not replace, visual review or independent scientific review.

The build script also runs a hidden-window Tkinter smoke check for page construction and navigation. To run it independently on Windows:

```powershell
.\.venv\Scripts\python.exe .\tests\gui_smoke.py
```

It checks the Dashboard, Organic, Analytical, Petroleum, Thermodynamics, Kinetics, and Settings pages using a temporary empty course folder. This verifies widget creation and page selection, not visual polish, screen-reader accessibility, or every input control.

## GUI and package checks

On Windows, launch the source app and built executable, confirm the main dashboard opens, navigate through Organic, Analytical, Petroleum, Thermodynamics, Kinetics, and Settings, and verify one calculator, course-folder selection, and a sample course document. `build_release.ps1` runs `tests/packaged_close_smoke.ps1` against the newly built EXE. Record completed checks in `PROJECT_AUDIT.md`. An unlaunched GUI or an old pre-existing EXE is not evidence that a new build works.

## Scientific test limits

The current tests cover every editable specialty calculator. They do not cover every branch of the recovered compiled chemistry core, GUI accessibility in screen readers, every document viewer, or every Windows version. Seven core modules have no paired source; those areas remain partially validated.
