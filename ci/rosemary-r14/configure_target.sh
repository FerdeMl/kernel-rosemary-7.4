#!/bin/bash
# Future offline builder configure-only gate. Never builds targets, never installs.
set -euo pipefail
[[ "$(id -u)" = 1700 && "$(uname -m)" = aarch64 && -f /.dockerenv && "${ROSEMARY_ARM64_BUILDER_ADMITTED:-}" = yes ]]
owner=$1
common=(-G Ninja -DCMAKE_BUILD_TYPE=None -DCMAKE_INSTALL_PREFIX=/usr)
case "$owner" in
 plasma-workspace)
  cmake -S src/cli-source -B src/configure-only "${common[@]}" -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_SKIP_INSTALL_RPATH=ON -DBUILD_TESTING=OFF
  ninja -C src/configure-only -t targets all | grep -F 'plasma-apply-colorscheme:'
  ;;
 plasma-nm)
  cmake -S src/plasma-nm-6.8.4 -B src/configure-only "${common[@]}" -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_SKIP_INSTALL_RPATH=ON -DBUILD_OPENCONNECT=OFF -DBUILD_TESTING=OFF
  grep -Fx 'BUILD_OPENCONNECT:BOOL=OFF' src/configure-only/CMakeCache.txt
  ;;
 plasma-settings)
  cmake -S src/plasma-settings-26.12.0 -B src/configure-only "${common[@]}" -DBUILD_TESTING=ON -DKDE_INSTALL_LIBDIR=lib -DKDE_INSTALL_USE_QT_SYS_PATHS=ON
  ;;
 plasma-login-manager)
  cmake -S src/plasma-login-manager-6.8.4 -B src/configure-only "${common[@]}" -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_SKIP_INSTALL_RPATH=ON -DBUILD_TESTING=OFF -DINSTALL_PAM_CONFIGURATION=OFF
  ninja -C src/configure-only -t targets all | grep -F 'plasma-login-greeter:'
  ;;
 kclock)
  python stage_clock_protocols.py --archive src/wayland-protocols-1.50-1-any.pkg.tar.xz --sig src/wayland-protocols-1.50-1-any.pkg.tar.xz.sig --pinned-ring archlinuxarm-public-keyring.gpg --out "$PWD/src/preflight-protocol"
  export PKG_CONFIG_PATH="$PWD/src/preflight-protocol/usr/share/pkgconfig"
  cmake -S protocol-cmake-probe -B src/preflight-protocol-probe -DEXPECTED_PROTOCOL_DATADIR="$PWD/src/preflight-protocol/usr/share/wayland-protocols"
  cmake -S src/kclock-26.12.0 -B src/configure-only "${common[@]}" -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_SKIP_INSTALL_RPATH=ON -DBUILD_TESTING=OFF -DBUILD_PLASMOID=ON -DKCLOCK_BUILD_SHELL_OVERLAY=ON
  grep -Fx 'KCLOCK_BUILD_SHELL_OVERLAY:BOOL=ON' src/configure-only/CMakeCache.txt
  ;;
 rosemary-games)
  cmake -S src/R8 -B src/configure-only "${common[@]}" -DCMAKE_INSTALL_LIBDIR=lib -DBUILD_TESTING=ON
  ninja -C src/configure-only -t targets all | grep -F 'rosemary-tests:'
  ;;
 plasma-mobile)
  cmake -S src/plasma-mobile-6.8.4 -B src/configure-only "${common[@]}" -DCMAKE_INSTALL_LIBDIR=lib -DCMAKE_INSTALL_LIBEXECDIR=lib -DKDE_INSTALL_LIBEXECDIR=lib -DBUILD_TESTING=OFF -DCMAKE_SKIP_INSTALL_RPATH=ON
  ;;
 *) exit 1;;
esac
