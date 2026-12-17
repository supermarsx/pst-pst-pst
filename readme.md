# pst-pst-pst

<img src="assets/pst-pst-pst.svg" width="72" alt="A cat running over an envelope">

A small, native Rust command-line tool for browsing and searching **Unicode Outlook PST archives** without Outlook.

[![PST CI](https://img.shields.io/github/actions/workflow/status/supermarsx/pst-pst-pst/ci.yml?branch=main&style=flat-square)](https://github.com/supermarsx/pst-pst-pst/actions/workflows/ci.yml)
[![Downloads](https://img.shields.io/badge/downloads-GitHub%20Releases-blue?style=flat-square)](https://github.com/supermarsx/pst-pst-pst/releases)

## Quick start

Get [a package from Releases](https://github.com/supermarsx/pst-pst-pst/releases) for your system and CPU (x64 or ARM64). Choose Windows Setup EXE or MSI, Linux AppImage or DEB, or a portable archive for Windows, Linux, or macOS. Verify the SHA-256 before running it.

See the [install guide](https://github.com/supermarsx/pst-pst-pst/blob/main/docs/install.md) for the Windows executable path, Linux commands, and portable options. PST PST PST runs in a terminal; there is no graphical mailbox window.

```sh
pst-pst-pst info archive.pst
pst-pst-pst folders archive.pst
pst-pst-pst messages archive.pst --folder /Inbox --limit 20
pst-pst-pst search archive.pst --query "invoice" --limit 20
pst-pst-pst extract archive.pst --message-id 2097188 --out message.json
pst-pst-pst export archive.pst --query "invoice" --out invoices.jsonl
```

Use an ID printed by `search` or `messages` from the **same archive**. Folder paths are exact: copy one from `folders`. Quote paths containing spaces. On Windows, a UNC path such as `"\\server\share\archive.pst"` uses your existing Windows share access. On Linux and macOS, pass a path on an already mounted SMB share. The app does not mount shares or handle SMB credentials.

## What this version does

- Opens the original PST **read-only**, and creates new output files without overwriting existing ones.
- Lists the real archive folders and messages. Search scans subjects, sender fields, and available plain text without setting up a database.
- Extracts one message as JSON or exports matching messages as JSON Lines.
- Does not support legacy ANSI PST, OST, MSG, recovering deleted mail, HTML-only/RTF body conversion, or attachment extraction. The older parser/index/TUI scaffolding is not invoked by the CLI.

Use a closed archive or a filesystem snapshot rather than reading a file Outlook is actively writing. Exported JSON contains message data in plain text; protect it like the original archive. An interrupted or failed export may leave a partial output file.

[Documentation](https://supermarsx.github.io/pst-pst-pst/) · [Cheat sheet](https://supermarsx.github.io/pst-pst-pst/cheat-sheet.html) · [Build and release notes](https://github.com/supermarsx/pst-pst-pst/blob/main/docs/development.md) · [MIT license](license)
