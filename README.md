# Linux 7.4 for Rosemary

Development repository for an ARM64 Linux kernel intended for the Xiaomi Redmi Note 10S / POCO M5s (codename `rosemary`, MediaTek MT6785), supporting an Arch Linux userspace.

## Project status

This repository is being prepared. Hardware support and the derivative kernel are still under validation. No bootable release is published here.

## Build plan

- Use a pinned Linux source revision and independently reviewed, license-compatible device adaptations.
- Preserve the target kernel release identity (`7.4.0`) and pair the kernel image, device tree and modules from the same build.
- Verify source, configuration, toolchain and artifact hashes before accepting a build.
- Validate in an isolated ARM64 virtual environment before any device-specific testing.

GitHub Actions is not enabled by any workflow in this repository yet. No compilation is requested or automatically triggered by this initial documentation.

## Distribution

Only material with verified origin and redistribution terms will be added. Firmware, personal backups, credentials, device data and local disk images are intentionally excluded.
