# Release process

## Current release

v1.0.0 is a private Windows x64 release. The repository does not include an open-source license, and the project must remain private until the owner confirms rights to the editable source, recovered bytecode, icon, assets, and third-party materials and chooses a license. The private release is not permission to redistribute the project.

## Build and verify

1. Use Windows x64 with Python 3.13.14 x64.
2. Install the pinned dependencies from `requirements-build.txt`.
3. Run `.\build_release.ps1`. It checks the interpreter and dependency versions, runs calculation tests, builds the GUI smoke check, compiles editable Python modules, builds the one-file executable, runs the packaged startup/close check, copies notices and license texts, and writes `dist/SHA256SUMS.txt`.
4. Launch the exact executable from `dist` and complete the interactive checks in [Testing](TESTING.md).
5. Review the archive and distribution contents for secrets, course files, unexpected dependencies, and incorrect license notices.
6. Attach the complete `dist` contents to the private GitHub release. Keep the hash manifest beside the executable.
7. Update `CHANGELOG.md`, `SECURITY.md`, and `PROJECT_AUDIT.md` for each version.

## Public release gate

Do not make this repository public or redistribute an executable until the owner has:

- Confirmed source, recovered bytecode, icon, and asset ownership and redistribution rights.
- Selected a license and confirmed the attribution author.
- Configured a private security-reporting contact and supported-version policy.
- Reviewed bundled third-party notices and the final dependency inventory.
- Completed the scientific review of bytecode-only legacy calculations or clearly removed unsupported claims.
- Captured release-candidate screenshots without local history or personal data.
- Recorded test, GUI, packaging, and archive-review evidence in `PROJECT_AUDIT.md`.

The existing CI workflow runs on pushes and pull requests. The manual candidate workflow produces a Windows artifact for review; it does not publish a release automatically.
