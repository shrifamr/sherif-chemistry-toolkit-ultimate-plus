# Architecture

## Runtime path

```text
main.py
  └─ sherif_chemistry_toolkit_ultimate_plus_visual_studio.py
       └─ sherif_chemistry_toolkit.main_window
            ├─ recovered main_window.pyc (base application shell)
            ├─ specialty_workspaces.py (editable study pages and calculators)
            ├─ kinetics_workspace.py → kinetics.py
            ├─ chemistry_core.py → recovered chemistry_core.pyc, with formula/mass overrides
            ├─ periodic_enhancements.py → periodic_table_data.py
            └─ app_settings.py (local course-folder configuration)
```

The application is a Tkinter desktop program. It retains the recovered base window and its useful screens, while editable modules add specialty workspaces, calculation guards, settings, and sourced periodic-weight metadata. PyInstaller uses `SherifChemistryToolkitUltimatePlus.spec` to collect the runtime and SymPy dependencies into one Windows executable.

## Editable boundaries

- `specialty_workspaces.py` contains the editable 38-calculator specialty engine and course-resource UI.
- `formula_parser.py` parses formulas and computes a disclosed molar-mass estimate.
- `periodic_table_data.py` holds all 118 periodic records and atomic-weight basis metadata.
- `chemistry_core.py` wraps the preserved core and replaces its formula/molar-mass behavior while re-exporting other legacy functions.
- `kinetics.py` owns kinetics equations and validation; `kinetics_workspace.py` owns their Tkinter forms and plotting presentation.
- `app_settings.py` isolates user-scoped settings persistence.
- `main_window.py` composes the recovered window, navigation, and editable pages.

## Recovered bytecode

Seven critical modules are present as `.pyc` without paired source: `__init__`, `chemistry_core`, `designers`, `main_window`, `periodic_table_data`, `theme`, and `widgets`. Their bytecode matches the local Python 3.13 runtime. Recovered disassembly and extraction artifacts are retained under `recovered/`. Do not edit or replace those files as though their full source were recovered. The project has no Git history, so original authorship and module provenance remain unknown.

## Data and trust boundaries

The process reads application resources and user-selected course files; only supported document/image extensions are offered by the browser. Before opening, paths are resolved and checked to stay under the selected course root. Opening a selected document is delegated to Windows' file association. Course files are not bundled. User settings and legacy history are local files. Fixed OSHA links open only after user action; the app does not submit calculations or course content to a server.

## Design decisions and limitations

- A strict shared formula parser avoids two inconsistent mass calculators.
- Atomic-weight metadata distinguishes abridged standard weights, CIAAW natural-material ranges, and NIST representative mass numbers.
- UI and business logic remain partly coupled in specialty pages; a wholesale rewrite would jeopardize unverified legacy behavior.
- The bytecode-only core prevents full source-level review, translation extraction, and complete calculation tracing.
- There is no license, package ownership record, or source-control history in the baseline. Open-source redistribution is not authorized by this local audit alone.
