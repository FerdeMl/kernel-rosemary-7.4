"""One reviewed upstream ARM64 virt build. Default is a closed review gate."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile

import preflight
from delivery import materialize_keyring, publish_verified, verify_bundle

HERE = Path(__file__).resolve().parent
EXTRA = {"SOURCE.json", "lab.fragment", "generic_lab.py", "delivery.py"}
N_SYMBOL = re.compile(r"# CONFIG_([A-Z0-9_]+) is not set")
Y_SYMBOL = re.compile(r"CONFIG_([A-Z0-9_]+)=(.+)")
REVIEW = "BUILD_GENERIC_ARM64_LAB"
EXPECTED_RELEASE = "7.4.0-generic-arm64-lab"
VM_PROFILE = 'generic-arm64-virt-plasma-zstd-waydroid-nft-audio-r04'
VM_MODULE_PATHS = frozenset((
    'kernel/drivers/block/loop.ko',
    'kernel/drivers/block/zram/zram.ko',
    'kernel/drivers/net/veth.ko',
    'kernel/fs/fuse/fuse.ko',
    'kernel/fs/overlayfs/overlay.ko',
    'kernel/lib/zstd/zstd_compress.ko',
    'kernel/mm/zsmalloc.ko',
    'kernel/net/802/psnap.ko',
    'kernel/net/802/stp.ko',
    'kernel/net/bridge/bridge.ko',
    'kernel/net/ipv4/netfilter/nf_defrag_ipv4.ko',
    'kernel/net/ipv6/netfilter/nf_defrag_ipv6.ko',
    'kernel/net/llc/llc.ko',
    'kernel/net/netfilter/nf_conntrack.ko',
    'kernel/net/netfilter/nf_nat.ko',
    'kernel/net/netfilter/nf_tables.ko',
    'kernel/net/netfilter/nft_chain_nat.ko',
    'kernel/net/netfilter/nft_masq.ko',
    'kernel/net/netfilter/nft_nat.ko',
    'kernel/sound/core/snd-pcm.ko',
    'kernel/sound/core/snd-timer.ko',
    'kernel/sound/core/snd.ko',
    'kernel/sound/soundcore.ko',
    'kernel/sound/virtio/virtio_snd.ko',
))
VM_PROFILE_CONFIG = {
    'BLK_DEV_LOOP': 'm',
    'BLK_DEV_ZONED_LOOP': 'n',
    'BRIDGE': 'm',
    'BRIDGE_NETFILTER': 'n',
    'FUSE_FS': 'm',
    'INOTIFY_USER': 'y',
    'MISC_FILESYSTEMS': 'y',
    'NETFILTER': 'y',
    'NETFILTER_ADVANCED': 'y',
    'NETFILTER_XTABLES': 'n',
    'NETFILTER_XTABLES_LEGACY': 'n',
    'NFT_COMPAT': 'n',
    'NFT_MASQ': 'm',
    'NFT_NAT': 'm',
    'NF_CONNTRACK': 'm',
    'NF_NAT': 'm',
    'NF_TABLES': 'm',
    'NF_TABLES_INET': 'y',
    'OVERLAY_FS': 'm',
    'SND': 'm',
    'SND_VIRTIO': 'm',
    'SOUND': 'm',
    'SQUASHFS': 'y',
    'SQUASHFS_LZ4': 'n',
    'SQUASHFS_LZO': 'n',
    'SQUASHFS_XATTR': 'y',
    'SQUASHFS_XZ': 'n',
    'SQUASHFS_ZLIB': 'n',
    'SQUASHFS_ZSTD': 'y',
    'TUN': 'n',
    'VETH': 'm',
    'ZRAM': 'm',
}


def require(test, why):
    if not test:
        raise ValueError(why)


def configuration(text):
    result = {}
    for line in text.splitlines():
        on = Y_SYMBOL.fullmatch(line)
        off = N_SYMBOL.fullmatch(line)
        if on or off:
            key = (on or off).group(1)
            require(key not in result, f"duplicate Kconfig symbol: {key}")
            result[key] = on.group(2) if on else "n"
    return result


def config_gate(request, actual):
    deviations = []
    for key, expected in VM_PROFILE_CONFIG.items():
        if request.get(key) != expected:
            deviations.append(f"CONFIG_{key}: profile must explicitly request {expected}")
    for key, value in request.items():
        found = actual.get(key, "n")
        if found != value:
            deviations.append(f"CONFIG_{key}: expected {value}, got {found}")
    selected = {
        "ARM64": "y", "MMU": "y", "OF": "y", "DMA_SHARED_BUFFER": "y", "MEMFD_CREATE": "y",
        "SECCOMP_FILTER": "y", "SECURITYFS": "y", "SECURITY_NETWORK": "y", "RUST_IS_AVAILABLE": "y",
        "COMPAT_BINFMT_ELF": "y", "ARM_ARCH_TIMER": "y", "ARM_AMBA": "y", "VIRTIO": "y",
        "PCI_HOST_COMMON": "y", "ZRAM_DEF_COMP": '"zstd"', "MODULE_COMPRESS": "n",
        "SND_PCM": "m", "SND_TIMER": "m", "LLC": "m", "STP": "m",
        "NF_DEFRAG_IPV4": "m", "NF_DEFRAG_IPV6": "m",
        "NF_TABLES_IPV4": "y", "NF_TABLES_IPV6": "y",
        "NF_NAT_MASQUERADE": "y", "SECURITY_APPARMOR": "y",
        "CGROUP_BPF": "y", "HARDENED_USERCOPY": "y", "FORTIFY_SOURCE": "y",
    }
    for key, value in selected.items():
        found = actual.get(key, "n")
        if found != value:
            deviations.append(f"CONFIG_{key}: expected {value}, got {found}")
    lsm = actual.get("LSM", "").strip('"').split(",")
    if "apparmor" not in lsm:
        deviations.append("CONFIG_LSM: AppArmor is missing from the active LSM list")
    if deviations:
        raise ValueError("effective Kconfig drift:\n  " + "\n  ".join(deviations))


def approved_bundle(digest):
    preflight.approved_inputs(digest)
    seen = set()
    for row in (HERE / "SHA256SUMS").read_text(encoding="ascii").splitlines():
        expected, file = row.split("  ", 1)
        if file in EXTRA:
            require(file not in seen and preflight.sha(HERE / file) == expected,
                    f"reviewed generic input differs: {file}")
            seen.add(file)
    require(seen == EXTRA, "generic lab manifest is incomplete")


def exec_cmd(*args, env=None, capture=False):
    return sp.run(args, env=env, check=True, text=True,
                  stdout=sp.PIPE if capture else None, timeout=14400).stdout


def fetch_public_archive(path, pin):
    exec_cmd("curl", "--fail", "--silent", "--show-error", "--location",
             "--proto", "=https", "--proto-redir", "=https", "--max-time", "300",
             "--max-filesize", str(pin["archive_bytes"]), "--output", str(path), pin["url"])
    require(path.stat().st_size == pin["archive_bytes"] and preflight.sha(path) == pin["archive_sha256"],
            "upstream release archive differs from approved signed bytes")


def guest(pin):
    require(HERE == Path("/inputs") and os.uname().machine == "x86_64" and os.getuid() != 0,
            "isolated non-root AMD64 build runner required")
    base = Path("/work")
    source, objects, out = base / "source", base / "objects", base / "artifact"
    for path in (source, objects, out):
        path.mkdir(exist_ok=False)
    package = Path("/linux-7.4.tar.xz")
    require(package.stat().st_size == pin["archive_bytes"] and preflight.sha(package) == pin["archive_sha256"],
            "release archive mismatch inside container")
    exec_cmd("tar", "--extract", "--xz", "--file", str(package), "--directory", str(source),
             "--strip-components=1", "--no-same-owner", "--no-same-permissions")
    epoch = datetime.fromtimestamp(pin["source_epoch"], timezone.utc)
    env = dict(PATH="/usr/sbin:/usr/bin:/sbin:/bin", HOME="/tmp", LC_ALL="C", LANG="C", TZ="UTC",
               ARCH="arm64", CROSS_COMPILE="aarch64-linux-gnu-", LOCALVERSION="",
               SOURCE_DATE_EPOCH=str(pin["source_epoch"]), KBUILD_BUILD_TIMESTAMP=epoch.strftime("%a %b %d %H:%M:%S UTC %Y"),
               KBUILD_BUILD_USER="ci", KBUILD_BUILD_HOST="generic-arm64-lab", KBUILD_BUILD_VERSION="1",
               KCONFIG_WARN_UNKNOWN_SYMBOLS="1", KCONFIG_WERROR="1")
    make = ("make", "--no-print-directory", "-C", str(source), "O=" + str(objects))
    exec_cmd(*make, "rustavailable", env=env)
    exec_cmd(*make, "allnoconfig", env=env | {"KCONFIG_ALLCONFIG": str(HERE / "lab.fragment")})
    config = objects / ".config"
    requested = configuration((HERE / "lab.fragment").read_text())
    config_gate(requested, configuration(config.read_text()))
    conf_sha = preflight.sha(config)
    release = exec_cmd(*make, "-s", "kernelrelease", env=env, capture=True).strip()
    require(release == EXPECTED_RELEASE == pin["kernelrelease"], "unexpected upstream lab kernelrelease")
    exec_cmd(*make, "-j4", "Image", "Image.gz", "modules", env=env)
    stage = out / "root"
    stage.mkdir()
    exec_cmd(*make, "modules_install", "INSTALL_MOD_PATH=" + str(stage), "INSTALL_MOD_STRIP=1",
             "DEPMOD=true", env=env)
    require(conf_sha == preflight.sha(config), "resolved configuration changed during build")
    modtree = stage / "lib/modules" / release
    for link in ("build", "source"):
        path = modtree / link
        require(not path.exists() or path.is_symlink(), "unexpected Kbuild staging link")
        if path.is_symlink():
            path.unlink()
    require(not any(p.is_symlink() for p in modtree.rglob("*")), "unexpected module-tree symlink")
    dep = sp.run(["depmod", "-ae", "-F", str(objects / "System.map"), "-b", str(stage), release],
                 text=True, stdout=sp.PIPE, stderr=sp.STDOUT, check=True, timeout=120)
    require(not dep.stdout.strip(), "depmod detected diagnostics")
    modules = sorted(modtree.rglob("*.ko"))
    module_paths = {p.relative_to(modtree).as_posix() for p in modules}
    require(module_paths == VM_MODULE_PATHS,
            f"VM module set differs: missing={sorted(VM_MODULE_PATHS - module_paths)}, "
            f"extra={sorted(module_paths - VM_MODULE_PATHS)}")
    dep_lines = (modtree / "modules.dep").read_text().splitlines()
    require({line.split(":",1)[0] for line in dep_lines} == {p.relative_to(modtree).as_posix() for p in modules},
            "module dependency inventory mismatch")
    for module in modules:
        elf = exec_cmd("aarch64-linux-gnu-readelf", "-h", str(module), capture=True)
        magic = exec_cmd("modinfo", "-F", "vermagic", str(module), capture=True).split()
        require("AArch64" in elf and magic and magic[0] == release, "module ABI mismatch")
    ids = re.findall(r"Build ID:\s+([0-9a-f]+)", exec_cmd(
        "aarch64-linux-gnu-readelf", "-n", str(objects / "vmlinux"), capture=True))
    require(len(ids) == 1, "absent or ambiguous kernel GNU Build ID")
    for name in ("Image", "Image.gz"):
        shutil.copyfile(objects / "arch/arm64/boot" / name, out / name)
    for name in ("System.map", "Module.symvers", ".config"):
        shutil.copyfile(objects / name, out / name)
    receipt = {
        "status": "GENERIC_ARM64_LAB_PACKAGED_NO_BOOT",
        "kernelrelease": release, "gnu_build_id": ids[0], "source": pin,
        "resolved_config_sha256": conf_sha, "recipe_manifest_sha256": preflight.sha(HERE / "SHA256SUMS"),
        "toolchain_inventory_sha256": json.loads((HERE / "SNAPSHOT.json").read_bytes())["expected_inventory_sha256"],
        "modules": len(modules), "vm_profile": VM_PROFILE, "dtb": "generated by emulator at boot; no board dtb packaged",
        "physical_permitted": False, "boot_verified": False,
    }
    (out / "RECEIPT.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file())
    (out / "SHA256SUMS").write_text("".join(f"{preflight.sha(p)}  {p.relative_to(out).as_posix()}\n"
                                           for p in files), encoding="ascii")
    print(json.dumps(receipt), flush=True)


def host(reviewed, pin):
    require(not preflight.admission_holds(os.environ, os.uname().sysname if hasattr(os, "uname") else ""),
            "manual AMD64 hosted lab required")
    approved_bundle(reviewed)
    snapshot = json.loads((HERE / "SNAPSHOT.json").read_bytes())
    materialize_keyring(HERE, snapshot["apt_keyring_sha256"])
    delivery = None

    def build(tag, work, guard):
        nonlocal delivery
        require(shutil.disk_usage(work).free >= 8*1024**3, "insufficient build workspace after toolchain")
        with tempfile.TemporaryDirectory(prefix="generic-arm64-kernel-", dir=work) as directory:
            root = Path(directory)
            build_root = root / "compile"
            build_root.mkdir()
            archive = root / "linux-7.4.tar.xz"
            fetch_public_archive(archive, pin)
            bind = lambda src, dst: f"type=bind,src={src},dst={dst}"
            name = "generic-arm64-lab-" + os.environ["GITHUB_RUN_ID"] + "-" + os.environ["GITHUB_RUN_ATTEMPT"]
            exist = sp.run(("docker", "container", "inspect", name), stdout=sp.DEVNULL, stderr=sp.DEVNULL)
            require(exist.returncode != 0, "generic run-scoped container already exists")
            try:
                exec_cmd("docker", "run", "--rm", "--pull", "never", "--platform", "linux/amd64",
                         "--name", name, *guard, "--user", f"{os.getuid()}:{os.getgid()}",
                         "--tmpfs", "/tmp:rw,nosuid,nodev,size=1g,mode=1777",
                         "--mount", bind(HERE, "/inputs") + ",readonly",
                         "--mount", bind(archive, "/linux-7.4.tar.xz") + ",readonly",
                         "--mount", bind(build_root, "/work"),
                         "--entrypoint", "/usr/bin/python3", tag, "-B", "/inputs/generic_lab.py", "--inside")
                output = build_root / "artifact"
                require(shutil.disk_usage(root).free >= 2*1024**3, "insufficient post-build workspace")
                archive_out = root / "generic-arm64-lab.tar.gz"
                exec_cmd("tar", "-czf", str(archive_out), "-C", str(output), ".")
                verified = verify_bundle(archive_out, EXPECTED_RELEASE, pin, reviewed,
                                         snapshot["expected_inventory_sha256"],
                                         vm_profile=VM_PROFILE, required_modules=VM_MODULE_PATHS)
                exported = publish_verified(archive_out, Path(os.environ["RUNNER_TEMP"]).resolve(strict=True),
                                            os.environ["GITHUB_RUN_ID"], os.environ["GITHUB_RUN_ATTEMPT"])
                require(preflight.sha(exported) == verified["sha256"], "staged archive hash changed")
                delivery = (exported, verified)
            finally:
                sp.run(("docker", "stop", "--time", "15", name), stdout=sp.DEVNULL,
                       stderr=sp.DEVNULL, check=False, timeout=35)

    preflight.execute(reviewed, after_probe=build)
    require(delivery is not None, "verified archive was not retained")
    exported, verified = delivery
    require(exported.is_file() and preflight.sha(exported) == verified["sha256"], "retained archive missing or changed")
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8", newline="\n") as output:
        print(f"archive_sha256={verified['sha256']}", file=output)
    print(json.dumps({"status": "GENERIC_LAB_ARTIFACT_STAGED", **verified}), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--execute")
    cli.add_argument("--reviewed-manifest-sha")
    cli.add_argument("--inside", action="store_true")
    opts = cli.parse_args()
    try:
        require(opts.inside or opts.execute == REVIEW, "review-only; explicit lab dispatch required")
        pin = json.loads((HERE / "SOURCE.json").read_bytes())
        if opts.inside:
            guest(pin)
        else:
            host(opts.reviewed_manifest_sha, pin)
    except (OSError, ValueError, KeyError, sp.SubprocessError) as err:
        print(f"HOLD: {err}")
        raise SystemExit(2)

