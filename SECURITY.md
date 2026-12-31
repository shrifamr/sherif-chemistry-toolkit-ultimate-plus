# Security policy

## Supported version

The current version is v1.0.0 in a private repository. No public release or public vulnerability-report contact is configured.

## Reporting a vulnerability

No verified private security contact is configured in this project. Do not publish exploit details or sensitive user data in a public issue. Use GitHub's private vulnerability reporting only if the repository owner enables it; otherwise contact the owner privately. A public reporting address and supported-version policy are required before a public release.

## Current security boundaries

- Calculations run locally. Fixed OSHA links are opened only when a user selects them.
- The selected course directory is browsed for a restricted set of extensions; paths are resolved and required to remain beneath the selected root before opening.
- Course files are not copied into the application or build.
- Course-folder settings are written as local JSON with an atomic replacement under the user's application-data folder.
- The recovered legacy core stores local calculation history. Its bytecode-only implementation has not been fully audited at source level.
- The Windows executable is unsigned. Verify its locally generated SHA-256 manifest before sharing it.

See `docs/PROJECT_AUDIT.md` for the scope, evidence, scan limitations, dependency review, and unresolved items.
