# Test fixture

`empty.pst` is Microsoft's `examples/Empty.pst` from the `outlook-pst` 1.2.0
crate, distributed under MIT (see `../../license-outlook-pst.txt`). It is an empty Unicode
Outlook mailbox structure, not recovered or user mail.

## Populated Unicode fixture

`populated.pst.gz` contains three invented messages and no attachments or credentials. All addresses use `example.invalid`. The uncompressed PST SHA-256 is `b513a7fe1b25d9c5308b3071bc7d7cd9d9d7d7fd8897df4345678fba0e3644d5`.

Generated twice with byte-identical output by [pst-writer at a6488b4](https://github.com/johnmcmillan/pst-writer/tree/a6488b441d6b38e370552d53ee41baeef6b74a84) (MIT, John McMillan Consulting LLC and PstBuilder contributors). Its separate `pst-extractor` 1.12.0 reader confirmed the three folder/message pairs and Unicode bodies. No Outlook interoperability is asserted. Neither Node tool is shipped or needed in CI.

To regenerate, build the pinned writer in a disposable directory using `npm ci --ignore-scripts` and `npm run build`, then run `node make-populated.mjs /path/to/writer/dist/index.js populated.pst` from this fixture directory. Compress with `gzip -n -c populated.pst > populated.pst.gz` and check the uncompressed digest.
