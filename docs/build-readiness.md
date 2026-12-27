# Build readiness

Status: preparation only. No build is authorized in GitHub Actions yet.

## Intended build

- Linux ARM64 for Rosemary (MT6785); cross-build on a Linux x86-64 runner.
- Target release: `7.4.0`.
- Record the exact upstream commit, ordered licensed patches, resolved kernel configuration and toolchain versions before activation.
- Use a clean output directory, check available storage, and publish only artifacts from a single successful build generation.
- Collect the kernel image, Rosemary device tree, module directory, System.map, Module.symvers, build metadata and a SHA-256 manifest. Verify architecture, kernel release, Build ID, and module compatibility before further tests.

## Gates before enabling the build

1. Review source provenance and redistribution terms, including every device-specific addition.
2. Admit the exact resolved configuration and matching source and toolchain.
3. Confirm runner capacity, artifact retention and any costs.
4. Review the workflow and explicitly authorize its first run.

The draft at `draft/kernel-build.workflow.disabled.yml` is outside the Actions workflow directory and its only job is disabled. It must not be moved or enabled until the gates are satisfied.

No firmware, proprietary blobs, personal data, local VM images, secrets or backups are needed in this repository.
