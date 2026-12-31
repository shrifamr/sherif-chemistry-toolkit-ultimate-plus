# Release process

## Current release

v1.0.0 is a public Windows x64 source and executable release. The owner has confirmed rights to the editable source, recovered bytecode, icon, assets, and third-party materials. The repository has no open-source license; public visibility and release downloads do not grant reuse rights.

## Build and verify

1. Use Windows x64 with Python 3.13.14 x64.
2. Install the pinned dependencies from `requirements-build.txt`.
3. Run `.\build_release.ps1`. It checks the interpreter and dependency versions, runs calculation tests, builds the GUI smoke check, compiles editable Python modules, builds the one-file executable, runs the packaged startup/close check, copies notices and license texts, and writes `dist/SHA256SUMS.txt`.
4. Launch the exact executable from `dist` and complete the interactive checks in [Testing](TESTING.md).
5. Review the archive and distribution contents for secrets, course files, unexpected dependencies, and incorrect license notices.
6. Attach the complete `dist` contents to the GitHub release. Keep the hash manifest beside the executable.
7. Update `CHANGELOG.md`, `SECURITY.md`, and `PROJECT_AUDIT.md` for each version.

## Public release gate

Before publishing future releases, review the following:

- Confirmed source, recovered bytecode, icon, and asset ownership and redistribution rights.
- Selected a license and confirmed the attribution author.
- Configured a private security-reporting contact and supported-version policy.
- Reviewed bundled third-party notices and the final dependency inventory.
- Completed the scientific review of bytecode-only legacy calculations or clearly removed unsupported claims.
- Captured release-candidate screenshots without local history or personal data.
- Recorded test, GUI, packaging, and archive-review evidence in `PROJECT_AUDIT.md`.

The existing CI workflow runs on pushes and pull requests. The manual candidate workflow produces a Windows artifact for review; it does not publish a release automatically.
