# Third-party notices

This audit records the pinned local environment and the upstream notices collected for a Windows candidate. Package metadata is not a substitute for reviewing license terms. Each notice link below points to a copied license/notice in `../licenses/`. Build/test tools are not application runtime dependencies solely because they are installed in the build environment.

| Component | Version | License terms | Scope and notice |
|---|---:|---|---|
| CPython | 3.13.14 | PSF-2.0 | Bundled runtime. [License](../licenses/Python-3.13.14-LICENSE.txt) |
| Tcl/Tk | 8.6 | Tcl/Tk license terms | Tkinter runtime. [License terms](../licenses/Tk-8.6-license.terms) |
| SymPy | 1.14.0 | BSD (upstream license text included) | Runtime calculator dependency. [License](../licenses/SymPy-1.14.0-LICENSE) |
| mpmath | 1.3.0 | BSD (upstream license text included) | SymPy runtime dependency. [License](../licenses/mpmath-1.3.0-LICENSE) |
| PyInstaller | 6.22.3 | GPL-2.0-or-later with bootloader exception; runtime hooks Apache-2.0 | Build tool and executable bootloader. [Terms](../licenses/PyInstaller-6.22.3-COPYING.txt) |
| PyInstaller Community Hooks | 2026.10 | Standard hooks GPL-2.0-or-later; runtime hooks Apache-2.0 | Build-time hooks; upstream license text included. [License details](../licenses/PyInstaller_Community_Hooks-2026.10-LICENSE) |
| altgraph | 0.17.5 | MIT | Build-time dependency. [License](../licenses/altgraph-0.17.5-LICENSE) |
| packaging | 26.0 | Apache-2.0 OR BSD-2-Clause | Build-time dependency; both license texts included. [Apache](../licenses/packaging-26.0-LICENSE.APACHE), [BSD](../licenses/packaging-26.0-LICENSE.BSD) |
| pefile | 2024.8.26 | MIT | Build-time dependency. [License](../licenses/pefile-2024.8.26-LICENSE) |
| pywin32-ctypes | 0.2.3 | BSD-3-Clause | Build-time dependency. [License](../licenses/pywin32-ctypes-0.2.3-LICENSE.txt) |
| setuptools | 82.0.1 | MIT | Build-time dependency. [License](../licenses/setuptools-82.0.1-LICENSE) |
| coverage.py | 7.17.5 | Apache-2.0 | Test-only dependency. [License](../licenses/coverage.py__test-only_-7.17.5-LICENSE.txt), [notice](../licenses/coverage.py__test-only_-7.17.5-NOTICE.txt) |

## Scope and unresolved ownership

The application runtime includes CPython/Tcl/Tk, SymPy, mpmath, and the PyInstaller bootloader. The PyInstaller spec collects SymPy submodules except its tests/benchmarks. The actual generated archive must still be inspected for the exact modules and runtime hooks included.

The project source, recovered bytecode, and icon have no verified ownership or redistribution terms. These dependency notices do not license the project itself; no project `LICENSE` is supplied. Do not redistribute until the owner confirms rights. See `RELEASE_PROCESS.md`.

Audit snapshot: 2026-11-27.
