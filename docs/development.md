# Development

Build with Rust 1.89 or newer:

```sh
cargo build --locked --release -p pst-pst-pst-cli
cargo test --locked --workspace --all-features
```

The released command lives in `crates/cli`. It reads Unicode PST files with Microsoft’s
MIT-licensed `outlook-pst` library. Its adapter uses `File::open` and passes a
read-only reader to the library rather than using its generic writable-open helper.

The CLI integration test uses a real empty PST to exercise metadata, folder listing,
no-result search and read-only source handling. CI builds the binary for Linux,
macOS and Windows (x64 and ARM64), and smoke-tests the executable from each archive. The Windows builds install and remove
both the MSI and Setup EXE. Linux runs the AppImage and installs and removes the DEB. Release CI requires
all six archives and eight Windows/Linux packages before issuing SHA-256 checksums.

The parser, index, export and terminal UI prototype crates remain in the workspace.
They are not part of the production CLI path and should not be used as evidence of
working OST, MSG, indexed search or attachment support. Historical plans are in the
[roadmap](roadmap.md).
