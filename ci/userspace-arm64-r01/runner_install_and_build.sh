#!/bin/bash
# R04: operate directly in the authenticated disposable native ARM64 container.
# No nested chroot; the OCI runtime supplies its own /proc and standard /dev.
set -euo pipefail
export LC_ALL=C.UTF-8 LANG=C.UTF-8 SYSTEMD_OFFLINE=1
[[ "$(uname -m)" = aarch64 && "$EUID" = 0 && "${ROSEMARY_ISOLATED_BUILD:-}" = 1 && -f /.dockerenv ]]
[[ -f /acquisition/ACQUISITION-RECEIPT.json && -f /acquisition/sources/SOURCE-RECEIPT.json ]]
[[ -f /acquisition/EXPECTED-PACKAGES.tsv && -d /out && -d /recipe && -z "$(ls -A /out)" ]]
# Bash does not normalize CRLF in arguments (R03 output verifier and final copy).
for shell_recipe in /recipe/runner_install_and_build.sh /recipe/build_targets.sh; do
    [[ -f "$shell_recipe" && ! -L "$shell_recipe" ]] || { echo 'HOLD shell recipe unavailable'; exit 1; }
    if LC_ALL=C grep -aUq $'\r' "$shell_recipe"; then echo "HOLD CR byte in shell recipe: $shell_recipe"; exit 1; else [[ "$?" = 1 ]] || { echo 'HOLD shell recipe CR check failed'; exit 1; }; fi
    /bin/bash -n "$shell_recipe"
done
printf 'LINUX_SHELL_RECIPE_LF_AND_SYNTAX_PASS\n'
# Fail before package installation if the normal isolated runtime is absent or live systemd is booted.
[[ -r /proc/self/stat && -r /proc/self/mountinfo && -c /dev/null && -w /dev/null ]]
awk '$5=="/proc" && / - proc / {p=1} END{exit !p}' /proc/self/mountinfo
[[ "$(cat /proc/1/comm)" != systemd && -x /usr/bin/systemd-notify ]]
if systemd-notify --booted; then echo 'HOLD: live service manager'; exit 1; else [[ "$?" = 1 ]] || { echo 'HOLD systemd boot-state probe failed'; exit 1; }; fi
[[ -x /usr/bin/vercmp && -x /usr/bin/pacman ]]
[[ "$(df -Pk / | awk 'NR==2{print $4}')" -ge 5767168 ]] || { echo 'HOLD root disk margin'; exit 1; }
printf 'OCI_RUNTIME_PROC_DEV_AND_EXISTING_VERCMP_PASS\n'
mkdir -p /tmp/rosemary-provider-gpg /tmp/rosemary-provider-cache
chmod 700 /tmp/rosemary-provider-gpg
cat > /tmp/rosemary-pacman.conf <<'CONF'
[options]
Architecture = aarch64
SigLevel = Required TrustedOnly
LocalFileSigLevel = Required TrustedOnly
RemoteFileSigLevel = Required TrustedOnly
CheckSpace
CONF
pacman-key --gpgdir /tmp/rosemary-provider-gpg --init
pacman-key --gpgdir /tmp/rosemary-provider-gpg --populate archlinuxarm
pacman-key --gpgdir /tmp/rosemary-provider-gpg --finger 68B3537F39A313B3E574D06777193F152BDBE6A6
mapfile -t packages < <(find /acquisition/packages -maxdepth 1 -type f \( -name '*.pkg.tar.xz' -o -name '*.pkg.tar.zst' \) | LC_ALL=C sort)
[[ "${#packages[@]}" = 714 ]]
for p in "${packages[@]}"; do [[ -f "$p.sig" && ! -L "$p" && ! -L "$p.sig" ]]; done
# These lists only describe the imported, signed bootstrap container, not any user OS.
cut -f1 /acquisition/EXPECTED-PACKAGES.tsv | LC_ALL=C sort > /tmp/rosemary-expected.names
[[ "$(wc -l < /tmp/rosemary-expected.names)" = 714 && -z "$(uniq -d /tmp/rosemary-expected.names)" ]]
pacman -Qq | LC_ALL=C sort > /tmp/rosemary-bootstrap.names
cp /tmp/rosemary-bootstrap.names /out/BOOTSTRAP-PACKAGES.names
p=(pacman --cachedir /tmp/rosemary-provider-cache --gpgdir /tmp/rosemary-provider-gpg --config /tmp/rosemary-pacman.conf)
# ALPM sometimes logs post-install error while returning 0; inspect the complete saved operation log.
assert_clean_alpm_log(){
    local log=$1 rc
    [[ -r "$log" ]] || { echo 'HOLD: ALPM log unavailable'; return 1; }
    if grep -Ei '(^error:|^fatal:|command failed to execute correctly|arithmetic syntax error|command not found|failed to update catalog|failed to (create|open|import)|/proc/ is not mounted|bad file descriptor|permission denied)' "$log"; then
        echo 'HOLD: ALPM scriptlet or hook error'; return 1
    else
        rc=$?; [[ "$rc" = 1 ]] || { echo 'HOLD: cannot inspect ALPM log'; return 1; }
    fi
}
# Remove only authenticated-bootstrap extras BEFORE upgrading. The entire set is
# classified, printed by the normal ALPM solver and compared before mutation.
# If any retained bootstrap package still requires an extra, HOLD, never force.
classify_preprune(){
    local wanted=$1 bootstrap=$2 extras=$3 kept=$4
    LC_ALL=C sort -cu "$wanted" && LC_ALL=C sort -cu "$bootstrap" || return 1
    [[ -s "$wanted" && -s "$bootstrap" ]] || return 1
    if grep -Ev '^[a-zA-Z0-9][a-zA-Z0-9_.+@:-]*$' "$wanted" "$bootstrap"; then return 1; else [[ "$?" = 1 ]] || return 1; fi
    comm -23 "$bootstrap" "$wanted" > "$extras" && comm -12 "$bootstrap" "$wanted" > "$kept" || return 1
    [[ -s "$kept" ]] || return 1
}
assert_exact_solver_plan(){
    local log=$1 prefix=$2 expected=$3 output=$4
    [[ -r "$log" && -s "$expected" ]] || return 1
    sed -n "s/^${prefix}://p" "$log" | LC_ALL=C sort > "$output" || return 1
    LC_ALL=C sort -cu "$output" && cmp -s "$expected" "$output" || { echo 'HOLD: ALPM solver target set differs'; return 1; }
}
classify_preprune /tmp/rosemary-expected.names /tmp/rosemary-bootstrap.names /tmp/rosemary-extras.names /tmp/rosemary-kept.names
mapfile -t extras < /tmp/rosemary-extras.names
printf 'BOOTSTRAP_EXTRAS_COUNT=%s\n' "${#extras[@]}"
cat /tmp/rosemary-extras.names
cp /tmp/rosemary-extras.names /out/REMOVED-BOOTSTRAP-EXTRAS.names
if (( ${#extras[@]} )); then
    # Save the complete initial dependency, conflict and reverse dependency metadata.
    pacman -Qi -- "${extras[@]}" | tee /tmp/rosemary-extra-metadata.log
    "${p[@]}" -R --print --print-format 'ROSEMARY_REMOVE:%n' -- "${extras[@]}" 2>&1 | tee /tmp/rosemary-remove-plan.log
    assert_clean_alpm_log /tmp/rosemary-remove-plan.log
    assert_exact_solver_plan /tmp/rosemary-remove-plan.log ROSEMARY_REMOVE /tmp/rosemary-extras.names /tmp/rosemary-remove-planned.names
    "${p[@]}" -R --noconfirm -- "${extras[@]}" 2>&1 | tee /tmp/rosemary-remove.log
    assert_clean_alpm_log /tmp/rosemary-remove.log
fi
pacman -Qq | LC_ALL=C sort > /tmp/rosemary-after-prune.names
cmp -s /tmp/rosemary-kept.names /tmp/rosemary-after-prune.names || { echo 'HOLD: preprune changed retained set'; exit 1; }
"${p[@]}" -Dk
# Read-only solver preview for all 714 desired packages before the signed transaction.
"${p[@]}" -U --print --print-format 'ROSEMARY_INSTALL:%n' -- "${packages[@]}" 2>&1 | tee /tmp/rosemary-install-plan.log
assert_clean_alpm_log /tmp/rosemary-install-plan.log
assert_exact_solver_plan /tmp/rosemary-install-plan.log ROSEMARY_INSTALL /tmp/rosemary-expected.names /tmp/rosemary-install-planned.names
printf 'ALPM_BOOTSTRAP_PREPRUNE_AND_714_SOLVER_PLAN_PASS\n'
"${p[@]}" -U --noconfirm -- "${packages[@]}" 2>&1 | tee /tmp/rosemary-install.log
assert_clean_alpm_log /tmp/rosemary-install.log
pacman -Qq | LC_ALL=C sort > /tmp/rosemary-after.names
cmp -s /tmp/rosemary-expected.names /tmp/rosemary-after.names || { echo 'HOLD: final package name set differs'; exit 1; }
"${p[@]}" -Dk
pacman -Q > /out/installed-build-root.tsv
python /recipe/verify_alpm_root.py /recipe/current-buildonly-lock.json /out/installed-build-root.tsv > /out/ALPM-RECEIPT.json
# Recheck the paths and two post-install operations that were broken in R01, without bypass.
[[ -x /usr/bin/vercmp && -f /usr/lib/systemd/catalog/dbus-broker-launch.catalog ]]
pacman -Qk dbus-broker fontconfig
systemd-tmpfiles --create 2>&1 | tee /tmp/rosemary-tmpfiles.log
assert_clean_alpm_log /tmp/rosemary-tmpfiles.log
journalctl --update-catalog 2>&1 | tee /tmp/rosemary-catalog.log
assert_clean_alpm_log /tmp/rosemary-catalog.log
printf 'ALPM_EXACT_714_AND_POST_INSTALL_HOOKS_PASS\n'
if getent passwd rosemary-build >/dev/null || getent passwd 1700 >/dev/null; then echo 'HOLD build UID collision'; exit 1; fi
useradd -m -u 1700 -s /bin/bash rosemary-build
b=/home/rosemary-build
mkdir -p "$b/work" "$b/out" "$b/gnupg"
chmod 700 "$b/gnupg"
for x in mobile settings greeter launcher clock merkuro; do cp -a "/recipe/$x" "$b/work/$x"; done
cp /recipe/build_targets.sh /recipe/verify_source_patchset.py /recipe/verify_outputs.py /recipe/SEALED-ROM-LIBRARY-NAME-ALLOWLIST.json "$b/work/"
cp /acquisition/sources/plasma-mobile-6.8.4.tar.xz{,.sig} "$b/work/mobile/"
cp /acquisition/sources/plasma-settings-26.12.0.tar.xz{,.sig} "$b/work/settings/"
cp /acquisition/sources/plasma-login-manager-6.8.4.tar.xz{,.sig} "$b/work/greeter/"
cp /acquisition/sources/kclock-26.12.0.tar.xz{,.sig} "$b/work/clock/"
cp /recipe/keys/archlinuxarm-public-keyring.gpg "$b/work/clock/"
cp /acquisition/sources/merkuro-26.12.0.tar.xz{,.sig} "$b/work/merkuro/"
cp /recipe/keys/kde-*.asc "$b/work/"
cp /recipe/current-buildonly-lock.json "$b/work/current-buildonly-lock.json"
chown -R 1700:1700 "$b/work" "$b/out" "$b/gnupg"
runuser -u rosemary-build -- /bin/sh -ec 'test "$(id -u)" = 1700; test -c /dev/null; test -w /dev/null; test -r /proc/self/stat; printf "" >/dev/null; test -w /home/rosemary-build/gnupg'
printf 'OCI_NONROOT_PROC_DEV_HOME_PASS\n'
runuser -u rosemary-build -- /usr/bin/env -i HOME=/home/rosemary-build USER=rosemary-build LOGNAME=rosemary-build PATH=/usr/bin:/bin LANG=C.UTF-8 LC_ALL=C.UTF-8 GNUPGHOME=/home/rosemary-build/gnupg MAKEFLAGS=-j2 CMAKE_BUILD_PARALLEL_LEVEL=2 /bin/bash /home/rosemary-build/work/build_targets.sh
/bin/bash /recipe/merkuro/verify_merkuro_replacement.sh "$b/out" /acquisition/packages/merkuro-26.12.0-1-aarch64.pkg.tar.xz
# Exact manifest regenerated after the isolated signature/ALPM receipt (no logs/private key exported).
(cd "$b/out" && find . -maxdepth 1 -type f ! -name SHA256SUMS -printf '%f\0' | LC_ALL=C sort -z | xargs -0 sha256sum > SHA256SUMS && sha256sum --strict -c SHA256SUMS)
# Copy only individual verified artifacts. Never preserve the builder's source
# directory ownership or permissions on the host runner's bind destination.
export_verified_build_outputs(){
    local src=$1 dest=$2 before after name mode
    local -a payload=(BUILD-RECEIPT.json KCLOCK-PROTOCOL-RECEIPT.json MERKURO-ALPM-RECEIPT.json ROSEMARY-LAB-PACKAGE-PUBLIC.asc SETTINGS-PACKAGE-RECEIPT.json kclock merkuro-26.12.0-1.2-aarch64.pkg.tar.xz merkuro-26.12.0-1.2-aarch64.pkg.tar.xz.sig plasma-login-greeter plasma-mobile-6.8.4-1.4-aarch64.pkg.tar.xz plasma-settings-26.12.0-1.3-aarch64.pkg.tar.xz rosemary-games-arm64.tar.gz)
    [[ -d "$src" && ! -L "$src" && -d "$dest" && ! -L "$dest" ]] || return 1
    before=$(stat -c '%u:%g:%a' "$dest") || return 1
    ( printf '%s\n' "${payload[@]}" SHA256SUMS | LC_ALL=C sort ) | cmp -s - <(find "$src" -mindepth 1 -maxdepth 1 -printf '%f\n' | LC_ALL=C sort) || { echo 'HOLD: source artifact set differs'; return 1; }
    for name in "${payload[@]}" SHA256SUMS; do
        [[ -f "$src/$name" && ! -L "$src/$name" && ! -e "$dest/$name" && ! -L "$dest/$name" ]] || { echo "HOLD: source type or destination collision: $name"; return 1; }
    done
    (cd "$src" && sha256sum -- "${payload[@]}" | cmp -s - SHA256SUMS) || { echo 'HOLD: source artifact manifest bytes differ'; return 1; }
    for name in "${payload[@]}" SHA256SUMS; do
        mode=0644; [[ "$name" != plasma-login-greeter && "$name" != kclock ]] || mode=0755
        install -m "$mode" -- "$src/$name" "$dest/$name" || return 1
    done
    after=$(stat -c '%u:%g:%a' "$dest") || return 1
    [[ "$before" = "$after" ]] || { echo 'HOLD: bind directory ownership/mode changed'; return 1; }
    cmp -s "$src/SHA256SUMS" "$dest/SHA256SUMS" && (cd "$dest" && sha256sum --strict -c SHA256SUMS) || return 1
    printf 'OUTPUT_EXACT_THIRTEEN_FILES_HASHED_BIND_METADATA_UNCHANGED\n'
}
export_verified_build_outputs "$b/out" /out
