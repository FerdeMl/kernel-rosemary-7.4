#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C.UTF-8
export SOURCE_DATE_EPOCH=1796316429
umask 022
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
cd -- "$here"
[[ "$EUID" -ne 0 && "$(uname -m)" == aarch64 ]] || { printf '%s\n' 'HOLD: use dedicated non-root ARM64 Arch build workspace'; exit 64; }
[[ "${ROSEMARY_CLEAN_BUILD_CLOSURE_VERIFIED:-}" == 1 ]] || { printf '%s\n' 'HOLD: operator must verify authenticated offline 679+35 build closure before execution'; exit 64; }
sha256sum --strict -c BUILD-SHA256SUMS 
python verify_build.py env INSTALLED-EXPECTED.tsv
makepkg --cleanbuild --check --log --noconfirm
mapfile -t packages < <(makepkg --packagelist)
[[ "${#packages[@]}" -eq 1 ]] || { printf '%s\n' 'HOLD candidate package count'; exit 65; }
python verify_build.py pkg "${packages[0]}" STOCK-FILES.txt > PACKAGE-RECEIPT.json
cat PACKAGE-RECEIPT.json

