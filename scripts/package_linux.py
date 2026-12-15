"""Build and smoke Linux installation assets from the native release binary."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import urllib.request

from package_release import DIST, PRODUCT, ROOT, release_version


RUNTIMES = {
    "x86_64": ("amd64", 62, "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46"),
    "aarch64": ("arm64", 183, "9a72a744d221576c9347ec074243acc5c3c7568896b12714e0e82e9f0bf47900"),
}


def elf_machine(path):
    with path.open("rb") as stream:
        header = stream.read(20)
    if len(header) != 20 or not header.startswith(b"\x7fELF\x02\x01"):
        raise ValueError(f"Not a 64-bit little-endian ELF: {path}")
    return struct.unpack("<H", header[18:20])[0]


def smoke(command, version, cwd):
    fixture = ROOT / "crates/cli/tests/fixtures/empty.pst"
    digest = hashlib.sha256(fixture.read_bytes()).digest()
    env = {**os.environ, "APPIMAGE_EXTRACT_AND_RUN": "1"}
    def invoke(*args):
        return subprocess.check_output(
            [command, *args], cwd=cwd, text=True, timeout=60, env=env
        )
    if invoke("--version").strip() != f"{PRODUCT} {version}":
        raise ValueError("Unexpected packaged CLI version")
    if json.loads(invoke("info", fixture))["format"] != "unicode-pst":
        raise ValueError("Packaged CLI cannot read the PST fixture")
    if not any(json.loads(row)["path"] == "/Deleted Items"
               for row in invoke("folders", fixture).splitlines()):
        raise ValueError("Packaged CLI cannot enumerate PST folders")
    if hashlib.sha256(fixture.read_bytes()).digest() != digest:
        raise ValueError("Packaged CLI changed the input bytes")


def build(target):
    arch = target.removesuffix("-unknown-linux-gnu")
    if target != f"{arch}-unknown-linux-gnu" or arch not in RUNTIMES or os.uname().machine != arch:
        raise ValueError(f"Unexpected native Linux target: {target}")
    deb_arch, machine, runtime_digest = RUNTIMES[arch]
    binary = ROOT / "target/release" / PRODUCT
    if elf_machine(binary) != machine:
        raise ValueError("Compiled binary is built for a different architecture")
    symbols = subprocess.check_output(["objdump", "-T", binary], text=True)
    glibc = max(tuple(map(int, v.split("."))) for v in re.findall(r"GLIBC_(\d+(?:\.\d+)+)", symbols))
    glibc_version = ".".join(map(str, glibc))

    version = release_version()
    DIST.mkdir(exist_ok=True)
    stem = f"{PRODUCT}-v{version}-{target}"
    deb = DIST / f"{stem}.deb"
    image = DIST / f"{stem}.AppImage"
    license_data = (ROOT / "license").read_bytes() + b"\n\n" + (
        ROOT / "crates/cli/license-outlook-pst.txt"
    ).read_bytes()

    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        staged = work / "package"
        bin_dir = staged / "usr/bin"
        bin_dir.mkdir(parents=True)
        executable = bin_dir / PRODUCT
        shutil.copyfile(binary, executable)
        executable.chmod(0o755)
        doc = staged / f"usr/share/doc/{PRODUCT}"
        doc.mkdir(parents=True)
        (doc / "copyright").write_bytes(license_data)
        metadata = staged / "DEBIAN"
        metadata.mkdir()
        (metadata / "control").write_text(
            f"Package: {PRODUCT}\nVersion: {version}\nArchitecture: {deb_arch}\n"
            f"Depends: libc6 (>= {glibc_version}), libgcc-s1\nSection: utils\nPriority: optional\n"
            "Maintainer: supermarsx <17675589+supermarsx@users.noreply.github.com>\n"
            "Description: Read, search and export mail from Unicode Outlook PST archives\n",
            encoding="utf-8",
        )
        subprocess.run(["dpkg-deb", "--root-owner-group", "--build", staged, deb], check=True)
        if subprocess.check_output(["dpkg-deb", "-f", deb, "Architecture"], text=True).strip() != deb_arch:
            raise ValueError("DEB metadata architecture mismatch")
        if subprocess.check_output(["dpkg-deb", "-f", deb, "Version"], text=True).strip() != version:
            raise ValueError("DEB metadata version mismatch")
        extracted = work / "deb"
        subprocess.run(["dpkg-deb", "-x", deb, extracted], check=True)
        smoke(extracted / "usr/bin" / PRODUCT, version, work)

        shutil.rmtree(metadata)
        shutil.copyfile(ROOT / "scripts/license-appimage-runtime.txt", doc / "appimage-runtime-license")
        apprun = staged / "AppRun"
        apprun.write_text(
            '#!/bin/sh\nset -eu\n'
            'self_dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)\n'
            f'exec "$self_dir/usr/bin/{PRODUCT}" "$@"\n', encoding="utf-8",
        )
        apprun.chmod(0o755)
        (staged / f"{PRODUCT}.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=PST PST PST\n"
            f"Exec={PRODUCT}\nIcon={PRODUCT}\nTerminal=true\nCategories=Utility;\n",
            encoding="utf-8",
        )
        svg = staged / f"{PRODUCT}.svg"
        shutil.copyfile(ROOT / "assets/pst-pst-pst.svg", svg)
        shutil.copyfile(svg, staged / ".DirIcon")
        filesystem = work / "payload.squashfs"
        subprocess.run(
            ["mksquashfs", staged, filesystem, "-noappend", "-all-root", "-comp", "gzip",
             "-processors", "2"], check=True,
        )
        # Upstream rolling asset from fedfad51acc2860b2916a1eef32ba4a500ff31ef.
        # Always fail closed if upstream replaces the bytes.
        url = f"https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-{arch}"
        with urllib.request.urlopen(url, timeout=60) as response:
            runtime = response.read(4 * 1024 * 1024 + 1)
        if hashlib.sha256(runtime).hexdigest() != runtime_digest or runtime[8:11] != b"AI\x02":
            raise ValueError("Unexpected AppImage type 2 runtime; update the reviewed SHA-256 pin")
        with image.open("wb") as stream, filesystem.open("rb") as payload:
            stream.write(runtime)
            shutil.copyfileobj(payload, stream)
        image.chmod(stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP | stat.S_IROTH | stat.S_IXOTH)
        if elf_machine(image) != machine:
            raise ValueError("AppImage runtime architecture mismatch")
        smoke(image, version, work)
    print(deb.name, image.name, f"glibc >= {glibc_version}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: package_linux.py <native-linux-target>")
    build(sys.argv[1])
