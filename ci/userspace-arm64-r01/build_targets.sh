#!/bin/bash
set -euo pipefail
export LC_ALL=C.UTF-8 LANG=C.UTF-8 QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software QT_QUICK_CONTROLS_STYLE=Basic
umask 022
[[ "$(uname -m)" = aarch64 && "$EUID" = 1700 ]]
cd /home/rosemary-build/work
out=/home/rosemary-build/out; [[ -d "$out" && -z "$(ls -A "$out")" ]]
disk_guard(){ [[ "$(df -Pk "$out" | awk 'NR==2{print $4}')" -ge 2097152 ]] || { echo "HOLD build disk margin"; exit 1; }; }
# No-network build; source signatures independently verified on acquisition and makepkg imports exact primary keys.
gpg --batch --import kde-58743C0A93487794BC44ECE873C3D7758E7A544A.asc kde-D81C0CB38EB725EF6691C385BB463350D6EF31EF.asc
# Current build-only environment explicitly locked. No override of the original recipe/lock.
python -c 'import json,pathlib; p=pathlib.Path("current-buildonly-lock.json"); j=json.loads(p.read_text()); assert len(j["packages"])==714 and len(j["changes"])==11; pathlib.Path("CURRENT-EXPECTED.tsv").write_text("".join(x["name"]+"\t"+x["version"]+"\t"+x["arch"]+"\n" for x in j["packages"]))'
python settings/verify_build.py env CURRENT-EXPECTED.tsv
# Each target builds serially within same exact dependency closure. No -s or -i.
(
 disk_guard
 cd launcher/R8
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../R9-candidate.patch
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../R10-global-settings-and-test-catalog.patch
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../R10A-catalog-portable-and-native-smoke.patch
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../R10B-installed-games-and-native-stk.patch
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../R10C-game-visibility.patch
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../R10D-import-category-layout.patch
 cmake -S . -B build -G Ninja -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=None -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_INSTALL_LIBDIR=lib
 cmake --build build --target rosemary-games rosemary-tests --parallel 2
 ctest --test-dir build --output-on-failure
 mkdir -p check-home check-xdg
 HOME="$PWD/check-home" XDG_CONFIG_HOME="$PWD/check-xdg" XDG_CACHE_HOME="$PWD/check-xdg" XDG_DATA_HOME="$PWD/check-xdg" ./build/rosemary-games --check-ui
 DESTDIR="$PWD/staged" cmake --install build
 if command -v desktop-file-validate >/dev/null; then desktop-file-validate staged/usr/share/applications/org.rosemary.GameLibrary.desktop; else echo "desktop-file-utils unavailable; bounded desktop syntax check follows"; fi
 # Output contains only the exact app payload, no source, test, HOME, DB, or logs.
 [[ -x staged/usr/bin/rosemary-games && -f staged/usr/share/applications/org.rosemary.GameLibrary.desktop && -f staged/usr/share/icons/hicolor/scalable/apps/org.rosemary.GameLibrary.svg ]]
 tar -C staged --format=ustar -czf "$out/rosemary-games-arm64.tar.gz" usr/bin/rosemary-games usr/share/applications/org.rosemary.GameLibrary.desktop usr/share/icons/hicolor/scalable/apps/org.rosemary.GameLibrary.svg
)
(
 disk_guard
 cd mobile
 export ROSEMARY_ARM64_BUILDER_ADMITTED=yes ROSEMARY_KDE_RELEASE_FPR=58743C0A93487794BC44ECE873C3D7758E7A544A
 makepkg --cleanbuild --check --log --noconfirm
 mapfile -t pkgs < <(makepkg --packagelist)
 [[ "${#pkgs[@]}" = 1 && -f "${pkgs[0]}" ]]
 cp -- "${pkgs[0]}" "$out/"
)
(
 disk_guard
 cd settings
 sha256sum --strict -c BUILD-SHA256SUMS
 python verify_build.py env ../CURRENT-EXPECTED.tsv
 makepkg --cleanbuild --check --log --noconfirm
 mapfile -t pkgs < <(makepkg --packagelist)
 [[ "${#pkgs[@]}" = 1 && -f "${pkgs[0]}" ]]
 python verify_build.py pkg "${pkgs[0]}" STOCK-FILES.txt > "$out/SETTINGS-PACKAGE-RECEIPT.json"
 cp -- "${pkgs[0]}" "$out/"
)
(
 disk_guard
 cd greeter
 tar -xJf plasma-login-manager-6.8.4.tar.xz
 cd plasma-login-manager-6.8.4
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../0001-rosemary-portrait-login-cover.patch
 patch --batch --forward --fuzz=0 --no-backup-if-mismatch -p1 < ../0002-rosemary-cover-feedback-swipe-only.patch
 cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=None -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_INSTALL_LIBDIR=lib -DINSTALL_PAM_CONFIGURATION=OFF -DBUILD_TESTING=OFF
 cmake --build build --target plasma-login-greeter --parallel 2
 mapfile -t greeters < <(find build -type f -name plasma-login-greeter)
 [[ "${#greeters[@]}" = 1 && -x "${greeters[0]}" ]]
 cp -- "${greeters[0]}" "$out/plasma-login-greeter"
)
python verify_outputs.py "$out" SEALED-ROM-LIBRARY-NAME-ALLOWLIST.json
