"""Build and validate portable archives for locked native CI builds."""

import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile
import tomllib
import zipfile


TARGETS = (
    "x86_64-unknown-linux-gnu",
    "aarch64-unknown-linux-gnu",
    "x86_64-apple-darwin",
    "aarch64-apple-darwin",
    "x86_64-pc-windows-msvc",
    "aarch64-pc-windows-msvc",
)
ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "release-dist"
PRODUCT = "pst-pst-pst"


def release_version():
    with (ROOT / "Cargo.toml").open("rb") as stream:
        version = tomllib.load(stream)["workspace"]["package"]["version"]
    if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.]+)?", version) is None:
        raise ValueError(f"Unsupported workspace release version: {version}")
    return version


def archive_name(version, target):
    suffix = "zip" if "windows" in target else "tar.gz"
    return f"{PRODUCT}-v{version}-{target}.{suffix}"


def binary_name(target):
    return PRODUCT + (".exe" if "windows" in target else "")


def write_archive(archive, target, files):
    if "windows" in target:
        with zipfile.ZipFile(archive, "w") as out:
            for name, contents in files.items():
                entry = zipfile.ZipInfo(name)
                entry.compress_type = zipfile.ZIP_DEFLATED
                out.writestr(entry, contents)
    else:
        with archive.open("wb") as stream:
            with gzip.GzipFile(filename="", mode="wb", fileobj=stream, mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w") as out:
                    for name, contents in files.items():
                        entry = tarfile.TarInfo(name)
                        entry.mode = 0o755 if name == binary_name(target) else 0o644
                        entry.size = len(contents)
                        out.addfile(entry, io.BytesIO(contents))


def read_archive(archive, target):
    expected = {binary_name(target), "LICENSE", "README.md"}
    if "windows" in target:
        with zipfile.ZipFile(archive) as source:
            names = source.namelist()
            if len(names) != len(expected) or set(names) != expected:
                raise ValueError(f"Unexpected ZIP contents: {archive}")
            return {name: source.read(name) for name in names}
    with tarfile.open(archive, mode="r:gz") as source:
        entries = source.getmembers()
        if len(entries) != len(expected) or {e.name for e in entries} != expected:
            raise ValueError(f"Unexpected tar contents: {archive}")
        if any(not entry.isfile() for entry in entries):
            raise ValueError(f"Non-file archive members: {archive}")
        executable = source.getmember(binary_name(target))
        if not executable.mode & 0o111:
            raise ValueError(f"Missing executable mode: {archive}")
        return {entry.name: source.extractfile(entry).read() for entry in entries}


def cli_help_is_valid(text):
    # Clap may include the executable suffix on Windows.
    usage = rf"^Usage:[ \t]+{re.escape(PRODUCT)}(?:\.exe)?[ \t]+(?:\[OPTIONS\][ \t]+)?<COMMAND>"
    return re.search(usage, text, re.MULTILINE | re.IGNORECASE) is not None and "Commands:" in text


def build_archive(target):
    facts = subprocess.check_output(["rustc", "+stable", "-vV"], text=True)
    if f"host: {target}" not in facts.splitlines():
        raise ValueError(f"Unexpected rustc host; expected {target}:\n{facts}")
    version = release_version()
    name = binary_name(target)
    binary = ROOT / "target" / "release" / name
    DIST.mkdir(exist_ok=True)
    archive = DIST / archive_name(version, target)
    files = {
        name: binary.read_bytes(),
        "LICENSE": (
            (ROOT / "license").read_bytes()
            + b"\n\nMicrosoft outlook-pst license\n\n"
            + (ROOT / "crates" / "cli" / "license-outlook-pst.txt").read_bytes()
        ),
        "README.md": (ROOT / "readme.md").read_bytes(),
    }
    write_archive(archive, target, files)
    packed = read_archive(archive, target)
    if packed != files:
        raise ValueError(f"Archive round trip changed its contents: {archive}")
    with tempfile.TemporaryDirectory() as temp_dir:
        unpacked = Path(temp_dir) / name
        unpacked.write_bytes(packed[name])
        unpacked.chmod(0o755)
        actual = subprocess.check_output([unpacked, "--version"], text=True, timeout=30)
        if actual.strip() != f"{PRODUCT} {version}":
            raise ValueError(f"Unexpected executable version: {actual}")
        help_text = subprocess.check_output([unpacked, "--help"], text=True, timeout=30)
        if not cli_help_is_valid(help_text):
            raise ValueError(f"Archived binary did not present CLI help: {help_text[:500]!r}")
        fixture = ROOT / "crates" / "cli" / "tests" / "fixtures" / "empty.pst"
        snapshot = hashlib.sha256(fixture.read_bytes()).digest()
        info = subprocess.check_output([unpacked, "info", fixture], text=True, timeout=30)
        folders = subprocess.check_output([unpacked, "folders", fixture], text=True, timeout=30)
        if json.loads(info)["format"] != "unicode-pst":
            raise ValueError("Archived binary could not read the PST fixture")
        if not any(json.loads(row)["path"] == "/Deleted Items" for row in folders.splitlines()):
            raise ValueError("Archived binary did not find the fixture's Deleted Items folder")
        if hashlib.sha256(fixture.read_bytes()).digest() != snapshot:
            raise ValueError("Archived binary changed the source PST bytes")
        print(actual.strip(), archive.name)


def verify():
    version = release_version()
    expected = {archive_name(version, target): target for target in TARGETS}
    files = {path.name: path for path in DIST.iterdir() if path.name != "SHA256SUMS.txt"}
    if set(files) != set(expected) or any(not path.is_file() for path in files.values()):
        raise ValueError(f"Release archives do not match the six expected targets: {sorted(files)}")
    hashes = []
    for name in sorted(expected):
        path = files[name]
        contents = read_archive(path, expected[name])
        if not all(contents.values()):
            raise ValueError(f"Empty release archive member: {path}")
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        hashes.append(f"{digest}  {name}\n")
    (DIST / "SHA256SUMS.txt").write_text("".join(hashes), encoding="utf-8", newline="\n")
    print(f"v{version}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    package = commands.add_parser("package")
    package.add_argument("target", choices=TARGETS)
    commands.add_parser("verify")
    args = parser.parse_args()
    if args.command == "package":
        build_archive(args.target)
    else:
        verify()


if __name__ == "__main__":
    main()
