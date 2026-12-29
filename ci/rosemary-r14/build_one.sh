#!/bin/bash
set -euo pipefail
[[ "$(id -u)" = 1700 && "$(uname -m)" = aarch64 && -f /.dockerenv && "${ROSEMARY_ARM64_BUILDER_ADMITTED:-}" = yes ]]
export LC_ALL=C.UTF-8 LANG=C.UTF-8 QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_QUICK_CONTROLS_STYLE=Basic MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=2
umask 022
owner=$1; mode=$2
case "$owner" in plasma-workspace|plasma-nm|plasma-mobile|plasma-settings|plasma-login-manager|kclock|rosemary-games);; *) exit 1;; esac
cd "/home/rosemary-build/work/$owner"
[[ -d "$GNUPGHOME" && -O "$GNUPGHOME" ]]
# Cumulative before/after file hashes inside prepare() and native gpg source verification.
# No skipping checks, dependency sync, automatic install or host access.
if [[ "$mode" = configurecheck ]]; then
  exec /bin/bash ../configure_target.sh "$owner"
fi
makepkg --verifysource
if [[ "$mode" = sourcecheck ]]; then
    makepkg --nobuild --cleanbuild --noconfirm
    # For each changed translation, check both syntax and format (not every unchanged upstream locale).
    python -c 'import json,sys,pathlib,subprocess; m=json.load(open("PATCHED-SOURCE-MANIFEST.json"))["changed"]; parents=[p for p in pathlib.Path("src").iterdir() if p.is_dir() and (p.name.startswith("plasma-") or p.name.startswith("kclock-") or p.name=="R8")]; assert len(parents)==1; [subprocess.run(["msgfmt","--check","--check-format","-o","/dev/null",str(parents[0]/q)],check=True) for q,r in m.items() if q.endswith(".po") and r["patchedSourceSha256"] is not None]'
    exit 0
fi
[[ "$mode" = build ]]
# Build starts only after the complete source/prepare preflight in all lanes has finished.
makepkg --cleanbuild --check --log --noconfirm
mapfile -t pkgs < <(makepkg --packagelist)
[[ "${#pkgs[@]}" = 1 && -f "${pkgs[0]}" && ! -L "${pkgs[0]}" ]]
expected=$(python -c 'import json,sys; print(json.load(open("../OWNER-PACKAGE-NAMES.json"))[sys.argv[1]])' "$owner")
[[ "$(basename "${pkgs[0]}")" = "$expected" ]]
case "$owner" in
 plasma-workspace) python verify_workspace_output.py "${pkgs[0]}";;
 plasma-settings) python verify_build.py pkg "${pkgs[0]}" STOCK-FILES.txt;;
 plasma-nm) python verify_nm_payload.py "${pkgs[0]}" STOCK-PAYLOAD-CONTRACT.json ../SEALED-ROM-LIBRARY-NAME-ALLOWLIST.json;;
esac
python ../verify_owner_archive.py "$owner" "${pkgs[0]}"
install -m0644 -- "${pkgs[0]}" "/home/rosemary-build/out/$expected"
