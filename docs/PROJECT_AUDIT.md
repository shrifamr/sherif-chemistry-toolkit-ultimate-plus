# Project Audit — Baseline

**Project:** Sherif Chemistry Toolkit Ultimate Plus  
**Audit date:** 2026-11-27  
**Audited path:** `D:\Projects\SherifChemistryToolkitUltimatePlus-2026-03-15-win64`  
**Status:** Baseline captured before remediation. This file is updated as implementation and verification proceed.

## Executive summary

This is a Windows desktop chemistry application built with Python and Tkinter. Its current layout combines editable Python modules with seven recovered Python bytecode modules. The editable shell loads the legacy `main_window.pyc` explicitly through `SourcelessFileLoader`; the chemistry engine, periodic table, theme, widgets, and design modules also have no matching `.py` source in the package. A recovery folder preserves the extracted bytecode, marshal files, and disassembly.

The app has an offline deterministic calculator suite and course-material links. The active navigation does not expose an AI workspace. Separate AI-related Python source files remain in the project directory but are not imported by the current shell or listed as PyInstaller hidden imports.

The most urgent verified scientific defect is the organic molar-mass parser: its table contains only 27 elements, and an empty group such as `()` can be accepted as a zero-mass formula. The recovered periodic-table bytecode exposes 118 entries, but no source or data provenance accompanies it; values for elements without standard atomic weights are presented as ordinary numeric masses. A trusted data source distinguishes interval standard weights and elements for which no standard value is assigned. The active calculations also lack automated scientific tests, equation-level result breakdowns, and centralized unit/data validation.

## Baseline inventory

### Runtime and framework

- Language: Python.
- Local build environment: Python 3.13.14; all seven recovered `.pyc` files have the matching Python magic number.
- GUI: Tkinter / ttk.
- Numerical dependency: SymPy 1.14.0 in the current virtual environment.
- Packager: PyInstaller 6.19.0 in the current virtual environment.
- Entry point: `main.py` imports `launch_app` from the package.
- Versioning: no application version constant or release metadata was found in the inspected source/configuration.
- Repository history: the project directory is not a Git repository, so commit history and tracked-file provenance are unavailable.

### Project structure and source recovery

Editable package modules include:

- `main_window.py`: UI shell, navigation, and delegation to recovered pages.
- `specialty_workspaces.py`: specialty calculators, learning notes, and resource browser.
- `kinetics.py` / `kinetics_workspace.py`: kinetics calculations and UI.
- `periodic_enhancements.py`: supplemental periodic-table descriptions.
- Legacy AI-related files: `chemistry_ai_workspace.py`, `chemistry_router.py`, `explanation_engine.py`, `input_parser.py`, `query_classifier.py`, and `output_formatter.py`.

Recovered bytecode files in `sherif_chemistry_toolkit`:

- `__init__.pyc`
- `chemistry_core.pyc`
- `designers.pyc`
- `main_window.pyc`
- `periodic_table_data.pyc`
- `theme.pyc`
- `widgets.pyc`

Matching bytecode, marshal extracts, and disassembly are retained under `recovered/`. The disassembly exposes core function names and imports, but it is not maintainable source and does not establish scientific correctness by itself. No decompilation is represented as successful source recovery.

### Feature inventory observed

- Reactions and stoichiometry: equation balancing, redox analysis, amount conversion, reaction stoichiometry, and percent yield.
- Solutions: strong-acid/base profiles, buffers, solubility/Ksp, common-ion and precipitation calculations.
- Electrochemistry: standard cell potentials, Nernst calculations, and concentration cells.
- Periodic table: 118 element records in the recovered runtime data, plus supplemental descriptions.
- Kinetics: rate-law evaluation/fitting, reaction-order analysis, half-life, concentration/time simulation, and plotting.
- Organic: formula mass, degree of unsaturation, yield, and atom economy.
- Analytical: molarity, dilution, titration, gravimetry, standard-solution mass, replicate statistics, strong-acid/base pH, buffer pH, and percent recovery.
- Petroleum: API/SG conversions, Celsius/Fahrenheit conversion, acid value, approximate two-stream blend, and fraction recovery.
- Thermodynamics: sensible heat, ideal-gas pressure, Gibbs energy, efficiency, first law, adiabatic mixing, Carnot bound, reversible adiabatic temperature, reversible isothermal work, and ideal-gas entropy.
- Mathematics: linear/quadratic equations and arithmetic/geometric sequences.
- Supply chain: EOQ, reorder point, inventory turnover, and days of supply.
- Safety: a 1–5 × 1–5 × 1–5 educational hazard-priority score with explicit non-regulatory caveats.
- Study Center, Design Studio, settings, and a local recent-history feature remain in the recovered application.

This is an observed inventory, not a claim that every calculation has passed validation.

## Baseline technical findings

### Scientific correctness and numerical handling

1. **Formula mass supports only 27 elements.** `ATOMIC_MASSES` in `specialty_workspaces.py` omits most recognized elements even though the legacy periodic table has 118 records.
2. **Malformed formula acceptance.** The parser can return 0 for `()`; nested empty groups can also contribute zero. This is scientifically misleading.
3. **No documented hydrate/isotope syntax.** Dot notation and isotope labels are not supported by the active formula-mass parser; behavior should be explicit.
4. **Periodic data provenance is absent.** The recovered table contains 118 records and numerical `atomic_mass` values, including values for Tc and Og, without a documented interpretation or reference in the module source. For elements with no CIAAW standard atomic weight, a mass number must be labeled as an isotope/representative value rather than silently treated as a standard weight.
5. **Strong acid/base pH is an ideal dilute estimate.** The formulas `-log10(C)` and `14 + log10(C)` ignore water autoionization and activities; they become misleading at extreme dilution and non-ideal concentration.
6. **Calculator assumptions vary by domain.** Several notes correctly call out ideal-gas, constant-heat-capacity, titration, and petroleum-test limitations, but outputs often show only a numerical result while the equation and assumptions are separated in short help text.
7. **No automated scientific test suite exists in the baseline.** Normal, boundary, invalid-input, unit, and reference-value cases have not yet been recorded for the calculator inventory.

Reference basis for the remediation: CIAAW publishes the current standard atomic-weight table and distinguishes intervals from elements with no standard value; OpenStax describes degree of unsaturation as ring/multiple-bond count; EIA documents the API formula and its 60 °F specific-gravity basis. See [CIAAW Standard Atomic Weights](https://ciaaw.org/atomic-weights.htm), [OpenStax: Degree of Unsaturation](https://openstax.org/books/organic-chemistry/pages/7-2-calculating-the-degree-of-unsaturation), and [EIA: API Gravity](https://www.eia.gov/tools/glossary/index.php?id=API_gravity).

### Persistence, files, and network

- The recovered chemistry core imports `json` and defines a history file in the current user’s home directory: `sherif_chemistry_studio_history.json`. The active settings page reports this location.
- Course browsing is rooted at `Path.home() / "Desktop" / "INDUSTRIAL CHEMISTRY" / "Level 2"`; it is not configurable in the baseline.
- The resource browser recursively lists selected document/image extensions and launches a selected local file via Windows `os.startfile`.
- The app opens three fixed OSHA web URLs from buttons. These are user-triggered external browser actions; no dynamic remote calculation service was found in the inspected editable source.
- No credential or token was found in the inspected editable source. The recovered binary still requires a complete post-change package review.
- No dedicated logging or database configuration was found in the inspected editable source. The legacy code is only partially auditable without source.

### Dependencies and packaging

- `requirements.txt` contains unpinned `sympy`.
- `requirements-build.txt` includes the runtime requirements and unpinned `pyinstaller`.
- The local virtual environment contains many packages beyond declared requirements, including `g4f`, `requests`, `aiohttp`, and Python decompilers. They are not declared by this project; the final build dependency graph and SBOM still need verification.
- `build_release.ps1` installs build requirements and runs PyInstaller. It does not run tests or create a release ZIP, despite the older `README.txt` claiming that it does.
- The spec collects package `.pyc` files and SymPy submodules. No hash-locked dependency set or automated Windows CI workflow was found.
- A prior `.exe`, build output, recovered archive, and temporary inspection scripts are present. The original executable and recovery artifacts are treated as preservation evidence.

## Baseline quality gates

| Gate | Baseline status | Evidence / reason |
|---|---|---|
| All source modules accounted for | FAIL | Seven important modules exist only as bytecode; no Git history is present. |
| No unexplained missing critical dependency | NOT TESTED | Build dependency graph and fresh-environment installation need verification. |
| Core scientific reference tests | FAIL | No test suite exists. |
| Invalid-input behavior | FAIL | The formula parser accepts `()` as zero mass. |
| Units and assumptions documented | FAIL | Documentation is incomplete and several outputs lack full method breakdowns. |
| Formula parser handles malformed input | FAIL | Empty group edge case is accepted; element coverage is incomplete. |
| Periodic table provenance documented | FAIL | No source/license/provenance is attached to recovered data. |
| User file path configurable | FAIL | Course root is hard-coded beneath Desktop. |
| Local data handling reviewed | NOT TESTED | JSON history exists; complete legacy storage behavior needs further examination. |
| Consistent accessible UI | NOT TESTED | No systematic interaction or accessibility audit has been completed. |
| English documentation complete | FAIL | Only short README files exist in baseline. |
| Localization infrastructure | FAIL | No centralized translation resources were found. |
| Security review documented | NOT TESTED | A managed standard security scan is in progress; manual review continues. |
| Dependency licenses reviewed | NOT TESTED | Dependency inventory collected; full license attribution remains. |
| README/contribution/GitHub readiness | FAIL | No license, contribution guide, issue templates, or CI workflow. |
| Reproducible Windows packaging | FAIL | Installer/build dependencies are unpinned and build workflow has no post-build validation. |
| Unsupported claims reviewed | NOT TESTED | Documentation drift is already present in `README.txt`; full claim review remains. |

## Audit limitations and next work

The audited tree has no Git metadata, so the prior authorship/history of compiled files and third-party data cannot be established. Python disassembly is retained as evidence but is not a replacement for original source. GUI interaction, final Windows packaging, licensing, and all legacy compiled calculations still require verification.

The final local engineering changes and their evidence are recorded below. Baseline findings above describe the recovered application before this audit; the report does not claim that opaque legacy calculations have been independently validated.

## Final verification (2026-11-27)

### Completed changes

- Replaced incomplete formula handling with a strict parser for all 118 element symbols, nested groups, and hydrate dot notation; malformed, charged, oversized, and unsupported formulas are rejected.
- Added attributed CIAAW/NIST atomic-weight data and clear representative-mass labels where no standard atomic weight is assigned.
- Reviewed and improved 38 editable specialty calculators across organic, analytical, petroleum, thermodynamics, mathematics, supply-chain, and safety areas; outputs disclose assumptions and units.
- Added finite-number, bounds, path-containment, file-extension, and scan-size checks; course-folder preferences are configurable and saved atomically in the user's app-data directory.
- Added user, developer, installation, testing, scientific-method, security, and local-release documentation, plus local Windows CI/release workflows.
- Fixed a startup race: the bytecode-only legacy maximize routine could show the root while initialization was still running. The compatibility wrapper now keeps it withdrawn until page setup is complete; the launch path no longer dispatches the full Tk event loop before showing the ready window.
- Pinned PyInstaller 6.22.3 and hooks 2026.10, enforced a PyInstaller minimum of 6.22.1, preserved old build licenses under `recovered/preserved/pre-build`, and made each distribution contain only the current license set.

### Verification evidence

| Check | Result | Evidence |
|---|---|---|
| Clean Windows x64 candidate build | PASS | `build_release.ps1` completed with Python 3.13.14, PyInstaller 6.22.3, and hooks 2026.10. |
| Automated calculation/data tests | PASS | 20 test methods passed, including reference and invalid-input cases for all 38 specialty calculators. |
| GUI source smoke test | PASS | Overview, Organic, Analytical, Petroleum, Thermodynamics, Kinetics, and Settings pages constructed and selected. |
| Packaged GUI startup/close | PASS | New one-file EXE displayed the expected title and closed after a Windows close request with no exception dialog. The check waits for the visible window and is run by `build_release.ps1`. |
| Dependency consistency and compile checks | PASS | `pip check` reported no broken requirements; build script byte-compiled the editable Python modules. |
| Distribution contents | PASS | Recursive PyInstaller archive review found no AI module names, user course files, Desktop paths, or unexpected `g4f`/requests/aiohttp dependencies. |
| Least-privilege manifest | PASS | The packaged manifest requests `asInvoker` with `uiAccess="false"`. |
| Distribution hashes | PASS | All 17 entries in `dist/SHA256SUMS.txt` matched the corresponding EXE, notice, and license files. |
| Selected-module branch coverage | 70% | Reported in [Testing](TESTING.md) for six editable calculation/data modules only; this is not whole-application coverage. |

Candidate executable: `dist/SherifChemistryToolkitUltimatePlus.exe`  
SHA-256: `119b3473b95dce65b565c39374c5b6b97ccda2af14993a15b97b552445309b37`

### Security and remaining limits

The managed Standard security scan completed as `156e931b-522e-4565-8c37-ad52ea8fb74a` against immutable snapshot digest `aeeaf3e768e44fb22b29ea15766b7cd805faa774fd109d752b80c4c9fd83fcce`. It reports one conditional medium-severity PyInstaller finding for the pre-remediation snapshot, which pinned 6.19.0 and used one-file packaging; the upstream bootloader advisory applies before 6.22.1 when the application runs elevated. The current tree pins 6.22.3, the built manifest requests `asInvoker`, and the final packaged candidate was rebuilt and smoke-tested. The scanner also recorded that the project directory changed during the scan; its finding applies to the bound snapshot, not the final tree. See the [PyInstaller security advisory](https://github.com/pyinstaller/pyinstaller/security/advisories/GHSA-9fxf-4qw3-ghmr).

The audit began as a local candidate. The v1.0.0 release update below records the current private repository and validation results. Public redistribution remains blocked because ownership and licensing for the original application, recovered bytecode, and assets are not independently established. Seven important runtime modules remain bytecode-only, no private vulnerability-report contact is configured, the executable is unsigned, and no complete independent review of compiled legacy calculations has been performed. The editable calculator tests and archive inspection do not resolve those gaps.

## v1.0.0 private release update (2026-12-31)

The project version is now 1.0.0. Required top-level `.pyc` runtime modules are explicitly tracked despite the general bytecode ignore rule. This release is kept in a private GitHub repository because ownership and redistribution rights for recovered code and assets are not independently established.

Release build and test results are recorded after running `build_release.ps1` against the exact source tree. The Windows executable is distributed as a private GitHub Release asset, with `THIRD_PARTY_NOTICES.md`, bundled license texts, and `SHA256SUMS.txt`.

