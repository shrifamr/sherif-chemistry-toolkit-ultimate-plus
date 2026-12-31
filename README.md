# Sherif Chemistry Toolkit Ultimate Plus

An offline-first Tkinter desktop study toolkit for university and industrial chemistry coursework. The application combines editable specialty workspaces with preserved legacy screens. Calculations are deterministic and local; there is no active AI chatbot or cloud calculation service.

> **Version 1.0.0 — private release.** This repository is private and has no open-source license. Rights to the recovered bytecode and assets have not been independently established, so do not make the repository public or redistribute the application until the owner confirms those rights and selects a license.

## Key capabilities

- **Organic chemistry:** molecular formula molar-mass estimates, degree of unsaturation, percent yield, and stoichiometric atom economy.
- **Analytical chemistry:** molarity, dilution, titration, gravimetry, solution preparation, replicate statistics, ideal strong-acid/base pH, buffer pH, and analytical recovery.
- **Petroleum chemistry:** API gravity and specific gravity conversion, acid value, approximate two-stream API blending, temperature conversion, and fraction recovery.
- **Thermodynamics:** sensible heat, ideal-gas pressure, Gibbs energy, heat-engine efficiency, first-law internal energy, adiabatic mixing, Carnot upper bound, adiabatic temperature, reversible isothermal work, and ideal-gas entropy.
- **Additional study tools:** reaction balancing, stoichiometry, acid/base and equilibrium, electrochemistry, kinetics, periodic table, Mathematics III, inventory, industrial-safety classroom aid, Study Center, and Design Studio.
- **Course materials:** browse a user-selected course folder without copying documents into the project or release.
- **Lab tools:** uncertainty propagation, smart unit conversion, titration and real-gas simulators with PNG plots, plugins, and a searchable SQLite lab notebook.

The specialty engine has 38 calculators. Its equations, inputs, units, reference examples, assumptions, and limitations are listed in [Scientific Methods](docs/SCIENTIFIC_METHODS.md). The advanced workspace adds uncertainty propagation, unit conversion, simulators, plots, plugins, and a lab notebook. Seven original legacy modules remain bytecode-only and are only partially auditable.

## Screenshots

The release package includes the Windows executable, third-party notices, bundled license texts, and a SHA-256 manifest. The current repository does not include screenshots because the application dashboard can display personal or local history data.

## Requirements

- Windows 10 or 11, 64-bit.
- Python 3.13.14 x64 and Tcl/Tk to run from source or build.
- Pinned runtime dependencies: SymPy 1.14.0 and mpmath 1.3.0.

The Windows release is built and validated with the pinned Python and PyInstaller versions. See [Installation](docs/INSTALLATION.md), [Testing](docs/TESTING.md), and [Release process](docs/RELEASE_PROCESS.md).

The packaged application is built locally with PyInstaller. It is currently unsigned.

## Run from source

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip==26.3
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\main.py
```

## Example calculations

| Example | Inputs | Result |
|---|---|---|
| Water molar-mass estimate | `H2O` | about 18.015 g/mol |
| Benzene DBE | C=6, H=6, N=0, X=0 | 4 |
| Dilution | 2 mol/L, 25 mL, target 0.5 mol/L | 100 mL final volume |
| API conversion | SG at 60 °F = 0.85 | about 34.9706 °API |
| Sensible heat | 100 g, 4.18 J g⁻¹ K⁻¹, 20→30 °C | 4180 J |

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Installation](docs/INSTALLATION.md)
- [Scientific methods](docs/SCIENTIFIC_METHODS.md)
- [Scientific references](docs/SCIENTIFIC_REFERENCES.md)
- [Testing](docs/TESTING.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Developer guide](docs/DEVELOPER_GUIDE.md)
- [Security review](SECURITY.md)
- [Third-party notices](docs/THIRD_PARTY_NOTICES.md)
- [Local release process](docs/RELEASE_PROCESS.md)
- [Baseline and final audit](docs/PROJECT_AUDIT.md)

## Testing

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Coverage and Windows build commands are in [Testing](docs/TESTING.md) and [Installation](docs/INSTALLATION.md).

## Course materials and privacy

By default, the app looks under `%USERPROFILE%\Desktop\INDUSTRIAL CHEMISTRY\Level 2`. Change it in **Settings → Course materials → Choose folder…**. The configured path is kept in the current user's application-data settings file. Calculation history from the recovered legacy core is stored locally in the user's home directory. No course files are bundled. The calculator pages do not send inputs to a remote service.

## Scientific limitations

Calculations depend on the displayed model and input units. Most omit experimental uncertainty, activity coefficients, non-ideal behavior, or equipment-specific corrections. API blending is approximate. Safety scoring is a classroom priority aid, not a regulatory or site assessment. No ASTM, ISO, API, IP, or laboratory-method certification is claimed. For the exact assumptions and validation limits, read [Scientific Methods](docs/SCIENTIFIC_METHODS.md).

## Contributing, citation, and license

Contribution and conduct guidance are provided locally in `CONTRIBUTING.md` and `CODE_OF_CONDUCT.md`. A license and `CITATION.cff` are intentionally not included because the original creator and redistribution rights are not verified. The project is therefore **not yet open-source release-ready**. See `docs/RELEASE_PROCESS.md` for ownership checks required before publication.

## Acknowledgments

Periodic-weight values cite CIAAW and NIST; selected chemistry equations cite OpenStax; API gravity cites the U.S. EIA. See [Scientific References](docs/SCIENTIFIC_REFERENCES.md). These sources are not endorsements of this application.
