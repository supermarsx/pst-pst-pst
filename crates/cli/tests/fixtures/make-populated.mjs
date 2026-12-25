// Generates only invented, unencrypted mail. Run with the pinned writer's built dist/index.js.
import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const [writerPath, outputPath] = process.argv.slice(2);
if (!writerPath || !outputPath) throw new Error('Usage: node make-populated.mjs WRITER_DIST_INDEX OUTPUT.pst');
const { MemorySink, PstStore, setRandom } = await import(pathToFileURL(resolve(writerPath)).href);
const inputs = JSON.parse(await readFile(new URL('./populated-input.json', import.meta.url), 'utf8'));
let seed = 0x2050;
setRandom(n => Uint8Array.from({ length: n }, () => {
  seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
  return seed >>> 24;
}));
const sink = new MemorySink();
const store = new PstStore(sink, 'PST PST PST synthetic fixture');
for (const { folder, subject, body } of inputs) {
  store.addMessage(store.folder(folder), {
    subject,
    body,
    senderName: 'Fixture Sender',
    senderEmail: 'sender@example.invalid',
    displayTo: 'Fixture Recipient',
    sent: new Date('2026-01-02T03:04:05Z'),
    received: new Date('2026-01-02T03:04:06Z'),
    recipients: [{ name: 'Fixture Recipient', email: 'recipient@example.invalid', type: 1 }],
    attachments: [],
  });
}
store.finish();
await writeFile(outputPath, Buffer.from(await sink.blob().arrayBuffer()), { flag: 'wx' });
