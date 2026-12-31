# Changelog

Changes are recorded here as an audit snapshot. No public release has been made and no previous semantic version could be verified from the project history.

## Local engineering audit — 2026-11-27

- Added a strict all-element formula parser with nested groups, hydrate notation, explicit syntax limits, and malformed-input rejection.
- Added CIAAW 2024 abridged weights/ranges and NIST 2024 representative mass-number labels with source metadata.
- Added scientific tests for all 38 specialty calculators, invalid inputs, boundary cases, formula parsing, selected legacy functions, kinetics, and settings.
- Corrected strong acid/base behavior at extreme dilution, titration/math input validation, kinetics finite-number handling, formula-mass result wording, and atomic-weight range precision.
- Added configurable course-folder settings, path containment checks, supported file extensions, and bounded resource scans.
- Pinned PyInstaller 6.22.3 and hooks 2026.10, added a build-time minimum-version guard, kept the root hidden until initialization completes despite the legacy maximize routine, and added a packaged startup/close smoke test.
- Added user, scientific, developer, security, installation, and local release documentation plus local GitHub templates/workflows.
- Did not add a license, citation author, creator claim, or public release because ownership and redistribution rights are unverified.

This entry describes local modifications, not a tagged or published version. See `docs/PROJECT_AUDIT.md` for exact test/build status.
