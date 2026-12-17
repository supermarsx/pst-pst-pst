# Command cheat sheet

Replace `"archive.pst"` with the path to your closed Unicode PST or a read-only
snapshot. The input archive is never modified. See [Install](install.md) if the
terminal cannot find `pst-pst-pst`.

## Inspect the archive and find a folder

```sh
pst-pst-pst info "archive.pst"
pst-pst-pst folders "archive.pst"
```

Copy the exact folder path from the results. Not every archive calls its inbox
`/Inbox`.

## List messages or search for text

```sh
pst-pst-pst messages "archive.pst" --folder "/Inbox" --limit 20
pst-pst-pst search "archive.pst" --query "invoice" --limit 20
```

The list shows the first matches in archive order, not necessarily the newest
messages. Search matches a case-insensitive substring in the subject, sender,
or available plain-text body. Add `--folder "/Inbox"` to search just one folder.

## Save one message or export matches

```sh
pst-pst-pst extract "archive.pst" --message-id 2097188 --out "message.json"
pst-pst-pst export "archive.pst" --folder "/Inbox" --query "invoice" --out "invoices.jsonl"
```

Replace `2097188` with an ID from `messages` or `search` on the **same archive**.
`extract` writes one JSON object. `export` writes one JSON object per line.
Both require a new output filename and refuse to overwrite existing files.
The output contains mail in plain text, so keep it private.

## Open an archive on a network share

**Windows PowerShell** (uses your existing share access):

```powershell
pst-pst-pst info '\\server\share\mail archive.pst'
```

**Linux/macOS** (use the path where you already mounted the share):

```sh
pst-pst-pst info "/path/to/mounted/share/mail archive.pst"
```

For file formats, limitations, and partial exports, see the [command guide](usage.md).
Run `pst-pst-pst <command> --help` for the flags supported by your installed version.
