"""Future manual runner preflight. Default prints HOLD without network or Docker."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import tempfile
import time
import urllib.request
from urllib.parse import quote, urlsplit


ROOT = Path(__file__).resolve().parent
GIB = 1024**3
HEX = re.compile(r"[a-f0-9]{64}")
POOL = re.compile(r"pool/(?:updates/)?main/[A-Za-z0-9/_.+~-]+\.deb")
BIND = "/preflight-readonly"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


class SnapshotOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_url(url):
    parsed = urlsplit(url)
    need(parsed.scheme == "https" and parsed.netloc == "snapshot.debian.org",
         "Debian Snapshot HTTPS origin required")


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), SnapshotOnly())


def download(url, dest, expected, limit, *, exact=None):
    check_url(url)
    hasher = hashlib.sha256()
    total = 0
    started = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": "Rosemary-toolchain-preflight"})
    with OPENER.open(req, timeout=30) as response, dest.open("xb") as out:
        need(response.status == 200, "incomplete Snapshot transfer")
        while chunk := response.read(1 << 20):
            total += len(chunk)
            need(total <= limit and time.monotonic() - started <= 180, "Snapshot transfer budget exceeded")
            hasher.update(chunk)
            out.write(chunk)
    need((exact is None or total == exact) and hasher.hexdigest() == expected,
         f"Snapshot payload mismatch: {dest.name}")


def release_fields(text):
    headers, sums = {}, {}
    section = False
    for line in text.splitlines():
        if line.startswith("-----BEGIN PGP SIGNATURE-----"):
            break
        if line == "SHA256:":
            section = True
            continue
        if section and line.startswith(" "):
            digest, size, path = line.split()
            need(path not in sums and HEX.fullmatch(digest), "invalid Release SHA256 row")
            sums[path] = (digest, int(size))
            continue
        section = False
        if line.startswith(("Codename: ", "Date: ", "Valid-Until: ")):
            key, value = line.split(": ", 1)
            need(key not in headers, "duplicate Release header")
            headers[key] = value
    return headers, sums


def check_release(text, suite, pin, now):
    headers, sums = release_fields(text)
    need(headers.get("Codename") == suite and "Date" in headers, "wrong Release identity")
    issued = parsedate_to_datetime(headers["Date"])
    need(issued <= now + timedelta(minutes=5), "Release date is in the future")
    if suite == "trixie-security":
        need("Valid-Until" in headers, "security Release has no validity bound")
    if "Valid-Until" in headers:
        need(issued <= now < parsedate_to_datetime(headers["Valid-Until"]), "Snapshot Release expired")
    path = "main/binary-amd64/Packages"
    need(sums.get(path + ".xz") == (pin["packages_xz_sha256"], pin["packages_xz_bytes"])
         and sums.get(path) == (pin["packages_sha256"], pin["packages_bytes"]),
         "Packages digest not bound to exact signed Release")


def package_tuple(row):
    return tuple(row[k] for k in ("Package", "Version", "Architecture"))


def matching_records(payload, candidates, suite):
    selected = set()
    for block in payload.split(b"\n\n"):
        head = block.partition(b"\n")[0]
        if not head.startswith(b"Package: ") or head[9:] not in candidates:
            continue
        fields = {}
        for line in block.splitlines():
            key, sep, value = line.partition(b": ")
            if sep and key in (b"Package", b"Version", b"Architecture", b"SHA256", b"Size", b"Filename"):
                need(key.decode("ascii") not in fields, "duplicate package field")
                fields[key.decode("ascii")] = value.decode("ascii")
        selected.add((suite, package_tuple(fields), fields["SHA256"], fields["Size"], fields["Filename"]))
    return selected


def check_catalogue(packets, records):
    need(len(packets) == 234 and len({package_tuple(row) for row in packets}) == 234,
         "expected exact 234 package rows")
    for row in packets:
        for origin in row["origins"]:
            path = origin["filename"]
            need(POOL.fullmatch(path) and ".." not in path.split("/"), "unsafe pool path")
            need((origin["suite"], package_tuple(row), row["SHA256"], row["Size"], path) in records,
                 f"signed package record missing: {row['Package']}")
        need(bool(row["origins"]), "missing package origin")


def command(*args, capture=False, timeout=120):
    return sp.run(args, check=True, text=True, stdout=sp.PIPE if capture else None,
                  timeout=timeout).stdout


def signed_indexes(conf, cache, packets):
    keyring = ROOT / "debian-archive-keyring.pgp"
    keys_home = cache / "gnupg"
    keys_home.mkdir(mode=0o700)
    need(sha(keyring) == conf["apt_keyring_sha256"], "Debian public keyring hash mismatch")
    names = {p["Package"].encode("ascii") for p in packets}
    all_records = set()
    for suite, pin in conf["snapshot"].items():
        release = cache / f"{suite}.InRelease"
        prefix = pin["root"] + f"dists/{suite}/"
        download(prefix+"InRelease", release, pin["inrelease_sha256"], 200000)
        verified = command("gpgv", "--homedir", str(keys_home), "--keyring", str(keyring),
                           "--status-fd", "1", str(release), capture=True)
        signers = {line.split()[2] for line in verified.splitlines() if line.startswith("[GNUPG:] VALIDSIG ")}
        need(signers == set(pin["authorized_signing_fingerprints"]), "unexpected Release signatures")
        check_release(release.read_text(encoding="utf-8"), suite, pin, datetime.now(timezone.utc))
        index = cache / f"{suite}.Packages.xz"
        download(prefix+"main/binary-amd64/Packages.xz", index, pin["packages_xz_sha256"],
                 pin["packages_xz_bytes"], exact=pin["packages_xz_bytes"])
        with lzma.open(index) as inp:
            content = inp.read(pin["packages_bytes"]+1)
        need(len(content) == pin["packages_bytes"]
             and hashlib.sha256(content).hexdigest() == pin["packages_sha256"], "expanded index mismatch")
        all_records |= matching_records(content, names, suite)
    check_catalogue(packets, all_records)


def inventory(raw):
    rows = set()
    for row in csv.reader(raw.splitlines(), delimiter="\t"):
        need(len(row) == 3 and row[2] in {"amd64", "all"} and all(row),
             "invalid installed inventory row")
        item = tuple(row)
        need(item not in rows, "duplicate installed inventory row")
        rows.add(item)
    return rows


def admission_holds(env, platform):
    return not (platform == "Linux" and env.get("GITHUB_ACTIONS") == "true"
                and env.get("RUNNER_OS") == "Linux" and env.get("RUNNER_ARCH") == "X64"
                and env.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
                and env.get("GITHUB_REPOSITORY") == "FerdeMl/kernel-rosemary-7.4"
                and env.get("GITHUB_REF") == "refs/heads/main")


class Disk:
    def __init__(self, work, docker):
        self.paths = (work, docker)
        self.minima = [None, None]

    def sample(self, stage, floors):
        remaining = [shutil.disk_usage(path).free for path in self.paths]
        self.minima = [min(prev, now) if prev is not None else now
                       for prev, now in zip(self.minima, remaining)]
        print(json.dumps({"stage": stage, "workspace_free": remaining[0],
                          "docker_free": remaining[1], "sampled_min_free": self.minima}), flush=True)
        for path, free, floor in zip(self.paths, remaining, floors):
            need(free >= floor and os.statvfs(path).f_favail >= 30000,
                 "insufficient runner storage or inodes")


def work_phase(args, disk):
    with sp.Popen(args) as child:
        limit = time.monotonic() + 1500
        try:
            while (rc := child.poll()) is None:
                need(time.monotonic() <= limit, "preflight build timeout")
                disk.sample("offline-stage-in-progress", (2*GIB, 2*GIB))
                time.sleep(3)
            need(rc == 0, "offline-stage failed")
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=12)
                except sp.TimeoutExpired:
                    child.kill()


def approved_inputs(reviewed):
    manifest = ROOT / "SHA256SUMS"
    need(HEX.fullmatch(reviewed or "") and sha(manifest) == reviewed, "independent input review missing")
    review_names = {"SNAPSHOT.json", "DEBIAN-INPUTS.json", "expected-r2-inventory.tsv",
                    "debian-archive-keyring.pgp.b64", "preflight.py", "Dockerfile.review",
                    "stage.sh", "verify-tools.sh"}
    checked = set()
    for line in manifest.read_text(encoding="ascii").splitlines():
        expected, name = line.split("  ", 1)
        if name in review_names:
            need(name not in checked and sha(ROOT / name) == expected, "reviewed input differs")
            checked.add(name)
    need(checked == review_names, "reviewed inputs are incomplete")


def execute(reviewed, after_probe=None):
    need(not admission_holds(os.environ, os.uname().sysname if hasattr(os, "uname") else ""),
         "manual AMD64 hosted preflight context required")
    approved_inputs(reviewed)
    conf = json.loads((ROOT / "SNAPSHOT.json").read_bytes())
    ledger = ROOT / "DEBIAN-INPUTS.json"
    target = ROOT / "expected-r2-inventory.tsv"
    need(sha(ledger) == conf["apt_ledger_sha256"] and sha(target) == conf["expected_inventory_sha256"],
         "locked closure integrity")
    packets = json.loads(ledger.read_bytes())["packages"]
    image = conf["base_image"]
    wd = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    docker = Path(command("docker", "info", "--format", "{{.DockerRootDir}}", capture=True).strip())
    need(docker.is_absolute(), "Docker data root unknown")
    tag = f"rosemary-toolchain-preflight:{os.environ['GITHUB_RUN_ID']}-{os.environ['GITHUB_RUN_ATTEMPT']}"
    need(re.fullmatch(r"rosemary-toolchain-preflight:[0-9]+-[0-9]+", tag), "bad run identity")
    with tempfile.TemporaryDirectory(prefix="rosemary-toolchain-", dir=wd) as path:
        work = Path(path)
        disk = Disk(work, docker)
        disk.sample("start", (10*GIB, 4*GIB))
        # Verify signed exact snapshots before any OCI pull or package payload.
        signed_indexes(conf, work, packets)
        command("docker", "pull", "--platform", "linux/amd64", image, timeout=300)
        disk.sample("after-base-pull", (8*GIB, 4*GIB))
        guard = ("--network", "none", "--read-only", "--cap-drop", "ALL",
                 "--security-opt", "no-new-privileges", "--pids-limit", "1024")
        fmt = "${binary:Package}\\t${Version}\\t${Architecture}\\n"
        bare = command("docker", "run", "--rm", "--pull", "never", "--platform", "linux/amd64",
                       *guard, "--user", "65534:65534", "--entrypoint", "/usr/bin/dpkg-query",
                       image, "-W", "-f="+fmt, capture=True)
        installed = inventory(bare)
        need(installed < inventory(target.read_text()), "bare Debian inventory is not an exact subset")
        print(f"base packages exact: {len(installed)}", flush=True)
        prior_tag = sp.run(("docker", "image", "inspect", tag), stdout=sp.DEVNULL, stderr=sp.DEVNULL)
        need(prior_tag.returncode != 0, "run-scoped local tag already exists")
        context = work / "context"
        context.mkdir()
        payload = context / "packages"
        payload.mkdir()
        for i, row in enumerate(packets):
            origin = row["origins"][0]
            base = conf["snapshot"][origin["suite"]]["root"]
            url = base + quote(origin["filename"], safe="/+~.")
            size = int(row["Size"])
            download(url, payload / f"{i:03}.deb", row["SHA256"], size, exact=size)
        dockerfile = context / "Dockerfile"
        shutil.copyfile(ROOT / "Dockerfile.review", dockerfile)
        shutil.copyfile(ROOT / "stage.sh", context / "stage.sh")
        shutil.copyfile(target, context / "expected-r2-inventory.tsv")
        need(f"FROM --platform=linux/amd64 {image}\n" in dockerfile.read_text(encoding="utf-8"),
             "Dockerfile base differs")
        disk.sample("after-package-cache", (8*GIB, 4*GIB))
        try:
            work_phase(("docker", "build", "--network=none", "--pull=false", "--no-cache",
                        "--tag", tag, str(context)), disk)
            disk.sample("after-offline-stage", (2*GIB, 2*GIB))
            option = f"type=bind,src={ROOT},dst={BIND},readonly"
            command("docker", "run", "--rm", "--pull", "never", "--platform", "linux/amd64",
                    *guard, "--user", "65534:65534", "--tmpfs", "/tmp:rw,nosuid,nodev,size=64m,mode=1777",
                    "--mount", option, "--entrypoint", "/bin/sh", tag, BIND + "/verify-tools.sh",
                    conf["gcc_host_sha256"], conf["gcc_target_sha256"], conf["expected_inventory_sha256"])
            disk.sample("after-runtime-probe", (2*GIB, 2*GIB))
            print(json.dumps({"status": "EPHEMERAL_TOOLCHAIN_PREFLIGHT_PASS",
                              "build_permitted": False, "final_oci_verified": False,
                              "sampled_min_free": disk.minima}), flush=True)
            if after_probe is not None:
                after_probe(tag, work, guard)
        finally:
            # Only the tag scoped to this manually dispatched run; no daemon prune.
            sp.run(("docker", "image", "rm", tag), check=False, timeout=60)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--execute", action="store_true")
    cli.add_argument("--reviewed-manifest-sha")
    opts = cli.parse_args()
    try:
        need(opts.execute, "review-only candidate; runner execution disabled by default")
        execute(opts.reviewed_manifest_sha)
    except (OSError, ValueError, KeyError, sp.SubprocessError) as exc:
        print(f"HOLD: {exc}")
        raise SystemExit(2)
