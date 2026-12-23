# Install pst-pst-pst

Versions v0.1.0 and v0.1.1 are preview releases. If GitHub lists no stable release, the downloadable packages are previews, not stable builds. Try them on a copy of a closed PST or on a known-good snapshot.

Open [GitHub Releases](https://github.com/supermarsx/pst-pst-pst/releases) and choose an asset that matches both your system and CPU (x64 or ARM64). Not every format is available for older versions.

| Platform | Installer or runnable package | Portable archive |
| --- | --- | --- |
| Windows | Setup EXE or MSI | ZIP |
| Linux | AppImage or DEB | TAR.GZ |
| macOS | Portable archive only | TAR.GZ |

Compare the download's SHA-256 with the entry in the same release's `SHA256SUMS.txt`.

On Windows, verify with `Get-FileHash .\your-download.zip -Algorithm SHA256`.
On Linux use `sha256sum your-download.tar.gz`; on macOS use
`shasum -a 256 your-download.tar.gz`. Substitute the actual download filename.

## Windows

Choose the Setup EXE for an interactive installer or the MSI for Windows Installer. Both install for your user, without changing PATH. If Windows warns that the file is unsigned, check the hash and make sure it came from the official release.

Open PowerShell and run the executable from its install folder:

```powershell
# Setup EXE
& "$env:LOCALAPPDATA\pst-pst-pst-setup\pst-pst-pst.exe" --help

# MSI
& "$env:LOCALAPPDATA\pst-pst-pst-msi\pst-pst-pst.exe" --help
```

Choose one installer, not both. Uninstall it from **Settings → Apps → Installed apps**. For the portable ZIP, extract it and run `.\pst-pst-pst.exe --help` in the extracted folder.

## Linux

For a compatible Debian or Ubuntu system, run `sudo apt install ./your-download.deb`, then `pst-pst-pst --help`. Remove it with `sudo apt remove pst-pst-pst`.

The AppImage is a terminal executable, not an installer. Run `chmod +x your-download.AppImage`, then `./your-download.AppImage --help`. If FUSE is unavailable, try `APPIMAGE_EXTRACT_AND_RUN=1 ./your-download.AppImage --help`. Both packages require a compatible system glibc. The DEB declares its minimum version.

For a portable TAR.GZ, extract the archive and run `./pst-pst-pst --help`.

## macOS

Extract the native TAR.GZ and run `./pst-pst-pst --help` from a terminal. The archive is not an installer or a signed app bundle.

## Build from source

From a trusted checkout, install using Rust and Cargo instead:

```sh
cargo install --locked --path crates/cli --bin pst-pst-pst
```

See the [usage guide](usage.md) for your first scan.
