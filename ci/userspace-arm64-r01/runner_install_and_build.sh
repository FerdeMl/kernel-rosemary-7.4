#!/bin/bash
# Runs inside authenticated disposable ALARM bootstrap container, network disabled.
set -euo pipefail
export LC_ALL=C.UTF-8 LANG=C.UTF-8
[[ "$(uname -m)" = aarch64 && "$EUID" = 0 && "${ROSEMARY_ISOLATED_BUILD:-}" = 1 ]]
[[ -f /acquisition/ACQUISITION-RECEIPT.json && -f /acquisition/sources/SOURCE-RECEIPT.json ]]
[[ -d /target && -d /out && -d /recipe && -z "$(ls -A /target)" && -z "$(ls -A /out)" ]]
# The helper is a different root; the exact 714-package build root starts empty.
mkdir -p /target/var/lib/pacman /target/var/cache/pacman/pkg /tmp/rosemary-provider-gpg
chmod 700 /tmp/rosemary-provider-gpg
cat > /tmp/rosemary-pacman.conf <<'CONF'
[options]
Architecture = aarch64
SigLevel = Required TrustedOnly
LocalFileSigLevel = Required TrustedOnly
RemoteFileSigLevel = Required TrustedOnly
CheckSpace
CONF
# Isolated keyring only; normal documented official package signer pinned by acquisition.
pacman-key --gpgdir /tmp/rosemary-provider-gpg --init
pacman-key --gpgdir /tmp/rosemary-provider-gpg --populate archlinuxarm
pacman-key --gpgdir /tmp/rosemary-provider-gpg --finger 68B3537F39A313B3E574D06777193F152BDBE6A6
mapfile -t packages < <(find /acquisition/packages -maxdepth 1 -type f \( -name '*.pkg.tar.xz' -o -name '*.pkg.tar.zst' \) | LC_ALL=C sort)
[[ "${#packages[@]}" = 714 ]]
for p in "${packages[@]}"; do [[ -f "$p.sig" && ! -L "$p" && ! -L "$p.sig" ]]; done
p=(pacman --root /target --dbpath /target/var/lib/pacman --cachedir /target/var/cache/pacman/pkg --gpgdir /tmp/rosemary-provider-gpg --config /tmp/rosemary-pacman.conf)
[[ "$(df -Pk /target | awk 'NR==2{print $4}')" -ge 5767168 ]] || { echo "HOLD root disk margin"; exit 1; }
"${p[@]}" -U --noconfirm -- "${packages[@]}"
"${p[@]}" -Dk
"${p[@]}" -Q > /out/installed-build-root.tsv
# Reconcile exact expected set and version/arch using native python from target.
mkdir -p /target/opt/rosemary-ci
cp /recipe/current-buildonly-lock.json /target/opt/rosemary-ci/lock.json
cp /recipe/verify_alpm_root.py /target/opt/rosemary-ci/verify.py
cp /out/installed-build-root.tsv /target/opt/rosemary-ci/observed.tsv
chroot /target /usr/bin/python /opt/rosemary-ci/verify.py /opt/rosemary-ci/lock.json /opt/rosemary-ci/observed.tsv > /out/ALPM-RECEIPT.json
# Establish private unprivileged build workspace, no daemon/host/phone access.
chroot /target /usr/sbin/useradd -m -u 1700 -s /bin/bash rosemary-build
b=/target/home/rosemary-build
mkdir -p "$b/work" "$b/out" "$b/gnupg"
chmod 700 "$b/gnupg"
for x in mobile settings greeter launcher; do cp -a "/recipe/$x" "$b/work/$x"; done
cp /recipe/build_targets.sh /recipe/verify_outputs.py /recipe/SEALED-ROM-LIBRARY-NAME-ALLOWLIST.json "$b/work/"
cp /acquisition/sources/plasma-mobile-6.8.4.tar.xz{,.sig} "$b/work/mobile/"
cp /acquisition/sources/plasma-settings-26.12.0.tar.xz{,.sig} "$b/work/settings/"
cp /acquisition/sources/plasma-login-manager-6.8.4.tar.xz{,.sig} "$b/work/greeter/"
cp /recipe/keys/kde-*.asc "$b/work/"
cp /target/opt/rosemary-ci/lock.json "$b/work/current-buildonly-lock.json"
chown -R 1700:1700 "$b/work" "$b/out" "$b/gnupg"
chroot /target /usr/bin/runuser -u rosemary-build -- /usr/bin/env -i HOME=/home/rosemary-build USER=rosemary-build LOGNAME=rosemary-build PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 GNUPGHOME=/home/rosemary-build/gnupg MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=2 /bin/bash /home/rosemary-build/work/build_targets.sh
# Only named verified package/binary/QML bundle+receipts. No rootfs or logs are exported.
[[ -f "$b/out/BUILD-RECEIPT.json" && -f "$b/out/SHA256SUMS" ]]
cp -a "$b/out/." /out/
