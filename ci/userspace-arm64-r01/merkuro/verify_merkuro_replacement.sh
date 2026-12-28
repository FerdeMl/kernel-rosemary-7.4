#!/bin/bash
# Strict native disposable-container ALPM package, lab-only key, verified rollback. No host/ROM trust change.
set -euo pipefail
[[ "$(uname -m)" = aarch64 && "$EUID" = 0 && "${ROSEMARY_ISOLATED_BUILD:-}" = 1 && -f /.dockerenv && "$(cat /proc/1/comm)" != systemd ]]
[[ "$#" = 2 && "$1" = /home/rosemary-build/out && "$2" = /acquisition/packages/merkuro-26.12.0-1-aarch64.pkg.tar.xz ]]
out=$1; stock=$2; candidate="$out/merkuro-26.12.0-1.2-aarch64.pkg.tar.xz"
[[ -f "$candidate" && ! -L "$candidate" && -f "$stock" && ! -L "$stock" && -f "$stock.sig" && ! -L "$stock.sig" ]]
[[ "$(pacman -Q merkuro)" = 'merkuro 26.12.0-1' ]]
work=$(mktemp -d /tmp/rosemary-merkuro-alpm.XXXXXXXX)
chmod 700 "$work"; mkdir -m 700 "$work/gnupg"
verifier=/recipe/merkuro/verify_merkuro_ownership.py
python "$verifier" package "$stock" "$candidate" > "$work/package.json"
# This key is temporary and only for validating the derivative in the lab. It is not an upstream or production signature.
gpg --homedir "$work/gnupg" --batch --pinentry-mode loopback --passphrase '' --quick-generate-key 'Rosemary isolated lab package test' ed25519 sign 7d
fpr=$(gpg --homedir "$work/gnupg" --batch --with-colons --list-secret-keys | awk -F : '$1=="fpr"{print $10}')
[[ "$fpr" =~ ^[0-9A-F]{40}$ ]]
gpg --homedir "$work/gnupg" --batch --export "$fpr" > "$work/lab-key.gpg"
gpg --homedir "$work/gnupg" --armor --batch --export "$fpr" > "$out/ROSEMARY-LAB-PACKAGE-PUBLIC.asc"
gpg --homedir "$work/gnupg" --batch --pinentry-mode loopback --passphrase '' --local-user "$fpr" --output "$candidate.sig" --detach-sign "$candidate"
gpgv --homedir "$work/gnupg" --keyring "$work/lab-key.gpg" --status-fd 1 "$candidate.sig" "$candidate" > "$work/signature.status"
[[ "$(awk '$1=="[GNUPG:]" && $2=="VALIDSIG"{print $3}' "$work/signature.status")" = "$fpr" ]]
# Existing disposable build keyring only. No SigLevel override and no key changes on the host.
pacman-key --gpgdir /tmp/rosemary-provider-gpg --add "$out/ROSEMARY-LAB-PACKAGE-PUBLIC.asc"
pacman-key --gpgdir /tmp/rosemary-provider-gpg --lsign-key "$fpr"
p=(pacman --cachedir /tmp/rosemary-provider-cache --gpgdir /tmp/rosemary-provider-gpg --config /tmp/rosemary-pacman.conf)
check_log(){
 local file=$1 rc
 if grep -Ei '(^error:|^fatal:|command failed to execute correctly|arithmetic syntax error|command not found|failed to update catalog|failed to (create|open|import)|/proc/ is not mounted|bad file descriptor|permission denied)' "$file"; then echo 'HOLD ALPM replacement hook error'; return 1; else rc=$?; [[ "$rc" = 1 ]]; fi
}
plan(){
 local archive=$1 label=$2
 "${p[@]}" -U --print --print-format 'ROSEMARY_REPLACE:%n' -- "$archive" 2>&1 | tee "$work/$label-plan.log"
 check_log "$work/$label-plan.log"
 [[ "$(sed -n 's/^ROSEMARY_REPLACE://p' "$work/$label-plan.log")" = merkuro ]]
}
plan "$candidate" install
"${p[@]}" -U --noconfirm -- "$candidate" 2>&1 | tee "$work/install.log"
check_log "$work/install.log"
[[ "$(pacman -Q merkuro)" = 'merkuro 26.12.0-1.2' ]]
"${p[@]}" -Dk
pacman -Qk merkuro
python "$verifier" replacement "$stock" "$candidate" > "$work/replacement.json"
# Only replace this package in the unchanged dependency closure, verify exact 714 names/versions except Merkuro.
pacman -Q > "$work/after.tsv"
sed 's/^merkuro 26\.12\.0-1\.2$/merkuro 26.12.0-1/' "$work/after.tsv" | cmp -s - /out/installed-build-root.tsv
plan "$stock" rollback
"${p[@]}" -U --noconfirm -- "$stock" 2>&1 | tee "$work/rollback.log"
check_log "$work/rollback.log"
[[ "$(pacman -Q merkuro)" = 'merkuro 26.12.0-1' ]]
"${p[@]}" -Dk
pacman -Qk merkuro
pacman -Q | cmp -s - /out/installed-build-root.tsv
python "$verifier" rollback "$stock" "$candidate" > "$work/rollback.json"
python - "$work" "$out" "$fpr" <<'PY'
import pathlib as P,hashlib,json,sys
w=P.Path(sys.argv[1]);out=P.Path(sys.argv[2]);fpr=sys.argv[3]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r={"status":"ISOLATED_SIGNED_MERKURO_REPLACEMENT_AND_ROLLBACK_PASS_RUNTIME_HOLD","lab_signer_fingerprint":fpr,"lab_public_key_sha256":sha(out/"ROSEMARY-LAB-PACKAGE-PUBLIC.asc"),"derivative_signature_sha256":sha(out/"merkuro-26.12.0-1.2-aarch64.pkg.tar.xz.sig"),"package":json.loads((w/"package.json").read_text()),"replacement":json.loads((w/"replacement.json").read_text()),"rollback":json.loads((w/"rollback.json").read_text()),"all_714_stock_package_versions_restored":True,"upstream_or_production_signature":False,"sealed_guest_installation":False,"runtime_tested":False}
(out/"MERKURO-ALPM-RECEIPT.json").write_text(json.dumps(r,indent=2)+"\n")
PY
printf '%s\n' 'ISOLATED_SIGNED_MERKURO_REPLACEMENT_AND_ROLLBACK_PASS_RUNTIME_HOLD'
