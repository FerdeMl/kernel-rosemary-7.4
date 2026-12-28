"""Verify public key transport and the only output eligible for artifact upload."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import tarfile

ARCHIVE_NAME = "generic-arm64-lab.tar.gz"
KEYRING_NAME = "debian-archive-keyring.pgp"
PUBLIC_KEYRING_SHA256 = "506b815cbb32d9b6066b4a2aa524071e071761e7e7f68c3ac74f3061ba852017"
REQUIRED_FILES = {"Image", "Image.gz", ".config", "System.map", "Module.symvers", "RECEIPT.json"}
HEX = re.compile(r"[a-f0-9]{64}")


def digest_file(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def materialize_keyring(root, expected):
    if expected != PUBLIC_KEYRING_SHA256:
        raise ValueError("unexpected Debian keyring trust anchor")
    packed = (root / (KEYRING_NAME + ".b64")).read_bytes()
    if len(packed) > 80000 or b"\r" in packed or b"\x00" in packed:
        raise ValueError("invalid Debian keyring transport encoding")
    raw = base64.b64decode(b"".join(packed.split(b"\n")), validate=True)
    if base64.encodebytes(raw) != packed or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Debian public keyring bytes differ")
    path = root / KEYRING_NAME
    if path.is_symlink():
        raise ValueError("unsafe runtime keyring path")
    if path.exists():
        if not path.is_file() or digest_file(path) != expected:
            raise ValueError("unexpected existing runtime keyring")
    else:
        with path.open("xb") as file:
            file.write(raw)
    if digest_file(path) != expected:
        raise ValueError("reconstructed Debian keyring hash mismatch")
    return path


def verify_bundle(path, release, source, recipe, inventory, *,
                  vm_profile=None, required_modules=None):
    root = f"root/lib/modules/{release}/"
    files, auxiliary, seen = {}, {}, set()
    with tarfile.open(path, mode="r|gz") as archive:
        for item in archive:
            name = item.name.removeprefix("./").rstrip("/")
            if name in ("", ".") and item.isdir():
                continue
            parts = PurePosixPath(name).parts
            if (not parts or name.startswith("/") or "\\" in name or
                    any(part in (".", "..") for part in name.split("/")) or name in seen):
                raise ValueError("invalid or repeated tar member")
            seen.add(name)
            if item.isdir():
                if not (root.startswith(name + "/") or name.startswith(root + "kernel/") or
                        name == root + "kernel"):
                    raise ValueError(f"unexpected artifact directory: {name}")
                continue
            if not item.isfile() or item.issparse():
                raise ValueError("artifact contains a link or special file")
            suffix = name.removeprefix(root)
            module = name.startswith(root + "kernel/") and name.endswith(".ko")
            index = name.startswith(root) and re.fullmatch(r"modules\.[a-z0-9_.-]+", suffix)
            if not (name in REQUIRED_FILES | {"SHA256SUMS"} or module or index):
                raise ValueError(f"unexpected artifact member: {name}")
            reader = archive.extractfile(item)
            if name in {"SHA256SUMS", "RECEIPT.json"}:
                if item.size > 2**20:
                    raise ValueError("artifact metadata exceeds bound")
                data = reader.read()
                auxiliary[name] = data
                if name == "SHA256SUMS":
                    continue
                files[name] = hashlib.sha256(data).hexdigest()
            else:
                files[name] = hashlib.file_digest(reader, "sha256").hexdigest()
    if not REQUIRED_FILES <= files.keys() or "SHA256SUMS" not in auxiliary:
        raise ValueError("artifact manifest or required artifacts missing")
    expected = {}
    for line in auxiliary["SHA256SUMS"].decode("ascii").splitlines():
        hash_, name = line.split("  ", 1)
        if name in expected or not HEX.fullmatch(hash_):
            raise ValueError("invalid or repeated checksum")
        expected[name] = hash_
    if files != expected:
        raise ValueError("artifact member hash mismatch")
    receipt = json.loads(auxiliary["RECEIPT.json"])
    module_names = {name.removeprefix(root) for name in files
                    if name.startswith(root + "kernel/") and name.endswith(".ko")}
    modules = len(module_names)
    if required_modules is not None and module_names != required_modules:
        raise ValueError("archive VM module set differs from reviewed profile")
    if vm_profile is not None and receipt.get("vm_profile") != vm_profile:
        raise ValueError("archive VM profile differs from reviewed profile")
    if (receipt.get("status") != "GENERIC_ARM64_LAB_PACKAGED_NO_BOOT"
            or receipt.get("kernelrelease") != release or receipt.get("source") != source
            or receipt.get("recipe_manifest_sha256") != recipe
            or receipt.get("toolchain_inventory_sha256") != inventory
            or receipt.get("resolved_config_sha256") != files[".config"]
            or receipt.get("physical_permitted") is not False or receipt.get("boot_verified") is not False
            or receipt.get("modules") != modules or not modules
            or not re.fullmatch(r"[a-f0-9]{40}", receipt.get("gnu_build_id", ""))):
        raise ValueError("artifact receipt does not match reviewed build")
    return {"sha256": digest_file(path), "bytes": path.stat().st_size, "modules": modules}


def publish_verified(path, runner_temp, run_id, attempt):
    if not re.fullmatch(r"[0-9]+", run_id) or not re.fullmatch(r"[0-9]+", attempt):
        raise ValueError("invalid run identity")
    destination = runner_temp / f"generic-arm64-lab-{run_id}-{attempt}"
    destination.mkdir(mode=0o700, exist_ok=False)
    exported = destination / ARCHIVE_NAME
    os.replace(path, exported)
    return exported

