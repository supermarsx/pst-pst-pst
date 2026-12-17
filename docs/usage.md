# Browse, search and export a PST

For copy-and-paste examples grouped by task, see the [cheat sheet](cheat-sheet.md).

Start with a closed Unicode PST or a read-only snapshot. An archive that Outlook
is actively changing may produce inconsistent results. There is no password recovery.

```sh
pst-pst-pst info "archive.pst"
pst-pst-pst folders "archive.pst"
pst-pst-pst messages "archive.pst" --folder "/Inbox" --limit 20
pst-pst-pst search "archive.pst" --query "invoice" --limit 20
```

Folder paths match exactly. Copy one from the `folders` output. Search is a
case-insensitive substring scan of subject, sender, and available plain text.
Each output line is a separate JSON value.

```sh
pst-pst-pst extract "archive.pst" --message-id 2097188 --out message.json
pst-pst-pst export "archive.pst" --folder "/Inbox" --query "invoice" --out invoices.jsonl
```

Substitute a message ID listed by this archive. Extract and export create new
files; they refuse to overwrite existing files. An interrupted or errored export
may leave a partial output. Keep output files private; their contents are mail data.

On Windows, a UNC path works with your existing Windows share credentials.
On Linux or macOS, supply a path on an SMB share already mounted by the OS.
No network share is mounted or authenticated by the application.

Only Unicode PST is supported. ANSI PST, OST, MSG, attachment extraction,
compressed RTF and HTML-only body conversion are outside this version.
