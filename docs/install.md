# Install pst-pst-pst

1. Open [GitHub Releases](https://github.com/supermarsx/pst-pst-pst/releases).
2. Pick the archive for Windows, Linux or macOS and your CPU (x64 or ARM64).
3. Compare the download's SHA-256 with the entry in the same release's `SHA256SUMS.txt`.
4. Extract it. Run the contained executable from a terminal; there is no installer.

On Windows, verify with `Get-FileHash .\your-download.zip -Algorithm SHA256`.
On Linux use `sha256sum your-download.tar.gz`; on macOS use
`shasum -a 256 your-download.tar.gz`. Substitute the actual download filename.

From a trusted checkout, install using Rust and Cargo instead:

```sh
cargo install --locked --path crates/cli --bin pst-pst-pst
```

See the [usage guide](usage.md) for your first scan.
