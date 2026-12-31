# User guide

## What the application does

Sherif Chemistry Toolkit Ultimate Plus is an offline-first Windows desktop study tool. It combines editable course workspaces with recovered legacy chemistry screens. Calculators are deterministic local calculations; there is no active natural-language AI workspace or cloud calculation service.

## Workspaces

- **Organic chemistry:** formula molar-mass estimate, DBE, yield, atom economy, and review notes on functional groups, reactions, naming, isomerism, and spectroscopy.
- **Analytical chemistry:** molarity, dilution, titration, gravimetry, solution preparation, replicate statistics, acid/base and buffer pH, and recovery.
- **Petroleum chemistry:** API gravity/specific gravity conversion, temperature conversion, acid value, approximate two-stream API blending, and volume recovery, plus petroleum and biofuel study notes.
- **Thermodynamics:** sensible heat, ideal-gas pressure, Gibbs energy, efficiency, first law, adiabatic mixing, Carnot limit, adiabatic temperature, isothermal work, and ideal-gas entropy.
- **Mathematics III:** linear and quadratic equations, arithmetic and geometric sequences and sums.
- **Supply chain:** EOQ, reorder point, inventory turnover, and days of supply.
- **Industrial safety:** a classroom priority score, course resources, and links to official safety information.
- **Advanced workspace:** smart unit conversion, uncertainty propagation, titration and real-gas simulators with PNG export, plugins, and a searchable digital lab notebook with CSV and printable HTML export.
- **Existing legacy screens:** reaction balancing, stoichiometry, acid/base and equilibrium, electrochemistry, kinetics, periodic table, study center, and design studio. Some legacy modules are bytecode-only; see [scientific methods](SCIENTIFIC_METHODS.md) for the validation boundary.

The complete editable calculator list, formulas, inputs, units, examples, assumptions, and limitations is in [Scientific Methods](SCIENTIFIC_METHODS.md).

## Starting and navigating

Launch the installed `SherifChemistryToolkitUltimatePlus.exe`, or run `python .\main.py` from a source checkout. Choose a workspace from the left navigation. The specialty workspaces separate concept notes, calculators, and course resources into tabs. Enter values using the units shown next to each field, then calculate. Results include the calculated value, unit, method, and material assumptions where applicable.

For each result, verify that:

1. You used the correct sample, reaction, or process basis.
2. Volumes, masses, concentrations, coefficients, and temperatures follow the displayed units.
3. The stated assumptions are reasonable for your problem.
4. The result is consistent with a balanced equation or an independent check.

The window uses the product name **Sherif Chemistry Toolkit Ultimate Plus**. Settings shows the semantic application version and Windows build target.

## Example calculations

| Task | Inputs | Expected result |
|---|---|---|
| Molar mass of water | `H2O` | about 18.015 g/mol |
| Benzene unsaturation | C=6, H=6, N=0, X=0 | DBE = 4 |
| Dilution | 2 mol/L, 25 mL, target 0.5 mol/L | final volume 100 mL |
| API conversion | SG at 60 °F = 0.85 | about 34.9706 °API |
| Heat | 100 g, 4.18 J g⁻¹ K⁻¹, 20 °C to 30 °C | 4180 J |

These are educational examples. See [Scientific Methods](SCIENTIFIC_METHODS.md) for limitations and additional reference cases.

## Course materials

By default, the app looks for:

```text
%USERPROFILE%\Desktop\INDUSTRIAL CHEMISTRY\Level 2
```

To use another folder, open **Settings → Course materials → Choose folder…** and select the directory containing the subject folders. The selected path is stored in the user's local application settings. The app lists supported documents in place and opens a selected file with its registered Windows application. It does not copy course files into the application or release package. Resource scans are limited to at most 2,000 supported files and 20,000 directory entries.

Supported extensions include PDF, PowerPoint, Word, Excel, CSV, TXT, HTML, and common PNG/JPG images. Use the viewer's own safety settings for downloaded or macro-enabled documents.

## Data and privacy

Calculations are performed locally. The app stores the selected course-folder path in `%LOCALAPPDATA%\SherifChemistryToolkitUltimatePlus\settings.json` (or `%APPDATA%` fallback). The recovered legacy core also stores calculation history in a JSON file in the user's home directory. Course materials remain in their chosen locations. Resource buttons may open a fixed external OSHA information page in the default browser; no query or course document is sent by the calculation workspaces.

The user can reset the selected course folder by choosing another directory. The app does not currently provide an in-app history deletion or privacy export control.

## Limitations and safety

- Most calculators use ideal models and omit measurement uncertainty unless the method page says otherwise.
- Atomic-weight ranges and representative radioactive mass numbers are explicitly disclosed; uncertainty is not propagated.
- Some original legacy screens are bytecode-only and cannot be fully audited from source.
- No calculator is a certified laboratory method, process-control model, SDS, regulatory decision, or site procedure.
- The hazard-priority calculator is a classroom aid only; do not use its score to authorize or reject real work.

For installation and troubleshooting, see [Installation](INSTALLATION.md). For a technical description of calculation models, see [Scientific Methods](SCIENTIFIC_METHODS.md).
