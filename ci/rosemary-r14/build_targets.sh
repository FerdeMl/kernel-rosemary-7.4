#!/bin/bash
set -euo pipefail
[[ "$(id -u)" = 0 && "$(uname -m)" = aarch64 && -f /.dockerenv && "${ROSEMARY_ISOLATED_BUILD:-}" = 1 ]]
# Base 714 is already verified by preserved R13 signed pre-prune/transaction + hooks.
b=/home/rosemary-build
getent passwd rosemary-build >/dev/null && exit 1
getent passwd 1700 >/dev/null && exit 1
useradd -m -u 1700 -s /bin/bash rosemary-build
mkdir -p "$b/work" "$b/out" "$b/gnupg"
chmod 0700 "$b/gnupg"
# Signed source checkout exists only under bind /recipe; native source acquisition exists only under /acquisition.
# Preserve one independent output dir per owner and reject live-system execution.
owners=(plasma-workspace plasma-nm plasma-settings plasma-login-manager kclock rosemary-games plasma-mobile)
for owner in "${owners[@]}"; do
 cp -a "/recipe/$owner" "$b/work/"
done
cp /recipe/{verify_source_patchset.py,apply_cmake_insertions.py,verify_owner_archive.py,OWNER-PACKAGE-NAMES.json,OWNER-SOURCE-PLAN.json,SEALED-ROM-LIBRARY-NAME-ALLOWLIST.json,preflight_sources.py} "$b/work/"
cp /recipe/{build_one.sh,configure_target.sh} "$b/work/"
for owner in "${owners[@]}"; do
 case "$owner" in
 plasma-workspace|plasma-nm|plasma-login-manager|plasma-mobile) tarname="$owner-6.8.4.tar.xz";;
 plasma-settings|kclock) tarname="$owner-26.12.0.tar.xz";;
 rosemary-games) continue;;
 esac
 cp "/acquisition/sources/$tarname" "/acquisition/sources/$tarname.sig" "$b/work/$owner/"
done
for owner in plasma-workspace plasma-login-manager kclock; do
 case "$owner" in kclock) n=kclock-26.12.0-1-aarch64.pkg.tar.xz;; *) n="$owner-6.8.4-1-aarch64.pkg.tar.xz";; esac
 cp "/acquisition/packages/$n" "/acquisition/packages/$n.sig" "$b/work/$owner/"
done
chown -R 1700:1700 "$b/work" "$b/out" "$b/gnupg"
invoke(){ runuser -u rosemary-build -- env -i HOME="$b" USER=rosemary-build LOGNAME=rosemary-build PATH=/usr/bin:/bin GNUPGHOME="$b/gnupg" LC_ALL=C.UTF-8 LANG=C.UTF-8 ROSEMARY_ARM64_BUILDER_ADMITTED=yes PKGEXT=.pkg.tar.xz SRCPKGDEST= "$@"; }
invoke gpg --batch --import /recipe/keys/kde-58743C0A93487794BC44ECE873C3D7758E7A544A.asc /recipe/keys/kde-D81C0CB38EB725EF6691C385BB463350D6EF31EF.asc /recipe/keys/archlinuxarm-public-keyring.gpg
# All 7 exact cumulative source, source signature receipt and touched translation checks *before* any compile.
invoke python "$b/work/preflight_sources.py" "$b/work" /acquisition/sources/SOURCE-RECEIPT.json
# Native configure of Workspace in the locked 714 toolchain before other jobs. HOLD missing dependency rather than partial arch update.
invoke /bin/bash "$b/work/build_one.sh" plasma-workspace sourcecheck
invoke /bin/bash "$b/work/build_one.sh" plasma-workspace configurecheck
# Normal dependency/source checks for the five further independent recipes, prior to any long native job.
for owner in plasma-nm plasma-settings plasma-login-manager kclock rosemary-games; do
 invoke /bin/bash "$b/work/build_one.sh" "$owner" sourcecheck
 invoke /bin/bash "$b/work/build_one.sh" "$owner" configurecheck
done
# Coarse bounded parallelism: at most two 2-job native compiles, no concurrent signer or ALPM process.
pair(){
 local a="$1" c="$2" p1 p2 rc=0
 invoke /bin/bash "$b/work/build_one.sh" "$a" build & p1=$!
 invoke /bin/bash "$b/work/build_one.sh" "$c" build & p2=$!
 wait "$p1" || rc=1; wait "$p2" || rc=1
 [[ "$rc" = 0 ]]
}
pair plasma-workspace plasma-nm
pair plasma-settings plasma-login-manager
pair kclock rosemary-games
# Temporary *builder-only* signing trust. Only these two public packages; no durable/guest key.
# This key never leaves the disposable runner, never reused for release RPM/ALPM or VM installation.
G=$(mktemp -d /tmp/rosemary-pair-sign.XXXXXXXX); chmod 0700 "$G"
gpg --homedir "$G" --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Rosemary isolated ARM64 builder intermediate (not release)' rsa3072 sign 1d
finger=$(gpg --homedir "$G" --batch --with-colons --list-secret-keys | awk -F: '$1=="fpr"{print $10;exit}')
[[ "$finger" =~ ^[0-9A-F]{40}$ ]]
ring=/tmp/rosemary-pair-public.gpg
gpg --homedir "$G" --batch --export "$finger" > "$ring"
pairpkgs=("$b/out/plasma-workspace-6.8.4-1.1-aarch64.pkg.tar.xz" "$b/out/plasma-nm-6.8.4-1.1-aarch64.pkg.tar.xz")
for pkg in "${pairpkgs[@]}"; do
 gpg --homedir "$G" --batch --pinentry-mode loopback --passphrase '' -u "$finger" --detach-sign "$pkg"
 gpgv --homedir "$G" --keyring "$ring" --status-fd 1 "$pkg.sig" "$pkg" | grep -F "[GNUPG:] VALIDSIG $finger "
done
# Local trust only in original signed bootstrap's isolated pacman keyring; standard Required TrustedOnly throughout.
pacman-key --gpgdir /tmp/rosemary-provider-gpg --add "$ring"
pacman-key --gpgdir /tmp/rosemary-provider-gpg --lsign-key "$finger"
p=(pacman --cachedir /tmp/rosemary-provider-cache --gpgdir /tmp/rosemary-provider-gpg --config /tmp/rosemary-pacman.conf)
"${p[@]}" -U --print --print-format 'ROSEMARY_PAIR:%n %v' -- "${pairpkgs[@]}" > /tmp/pair-plan.log
sed -n 's/^ROSEMARY_PAIR://p' /tmp/pair-plan.log | LC_ALL=C sort > /tmp/pair-plan.tsv
printf '%s\n' 'plasma-nm 6.8.4-1.1' 'plasma-workspace 6.8.4-1.1' | cmp -s - /tmp/pair-plan.tsv
"${p[@]}" -U --noconfirm -- "${pairpkgs[@]}" 2>&1 | tee /tmp/pair-install.log
if grep -Ei '(^error:|^fatal:|command failed|command not found|permission denied)' /tmp/pair-install.log; then exit 1; fi
"${p[@]}" -Dk
python -c 'import json,subprocess; a={x["name"]:x["version"] for x in json.load(open("/recipe/current-buildonly-lock.json"))["packages"]}; a.update({"plasma-workspace":"6.8.4-1.1","plasma-nm":"6.8.4-1.1"}); b=dict(l.split() for l in subprocess.check_output(["pacman","-Q"],text=True).splitlines()); assert len(a)==714 and a==b'
invoke /bin/bash "$b/work/build_one.sh" plasma-mobile sourcecheck
invoke /bin/bash "$b/work/build_one.sh" plasma-mobile configurecheck
invoke /bin/bash "$b/work/build_one.sh" plasma-mobile build
# Raw build outputs for later independent authorized sign/release; builder-only signatures NEVER exported.
python -c 'import json,pathlib; d=pathlib.Path("/home/rosemary-build/out"); names=set(json.load(open("/recipe/OWNER-PACKAGE-NAMES.json")).values()); expected=names|{"plasma-workspace-6.8.4-1.1-aarch64.pkg.tar.xz.sig","plasma-nm-6.8.4-1.1-aarch64.pkg.tar.xz.sig"}; assert set(x.name for x in d.iterdir())==expected'
before=$(stat -c '%u:%g:%a' /out)
for name in $(python -c 'import json;print(*json.load(open("/recipe/OWNER-PACKAGE-NAMES.json")).values())'); do
 [[ -f "$b/out/$name" && ! -L "$b/out/$name" && ! -e "/out/$name" && ! -L "/out/$name" ]]
 install -m0644 "$b/out/$name" "/out/$name"
done
[[ "$(stat -c '%u:%g:%a' /out)" = "$before" ]]
(cd /out && find . -maxdepth 1 -type f ! -name FINAL-SHA256SUMS -printf '%f\0' | LC_ALL=C sort -z | xargs -0 sha256sum > FINAL-SHA256SUMS && sha256sum --strict -c FINAL-SHA256SUMS)
printf '%s\n' 'BUILD OUTPUTS UNSIGNED NOT RELEASE ACCEPTED; separate signed owner/ABI/U1/VM acceptance required'
