#!/usr/bin/env python3
"""Slim index.html for hosted deployment (the Vercel build step).

Materialises assets/ from the embedded TEXB64 payloads - the embedded bytes ARE
the pinned bytes (manifest.json sha256 verified) - then replaces each base64
payload in index.html with '' so hosted mode loads assets/<file> over http
instead of carrying ~14 MB of base64 inside the HTML.

P43: the committed index.html is slim and assets/ is committed next to it, so both
http:// and file:// load textures by relative paths; a fat single-file variant can be
regenerated on demand with tools/embed.py. This rewrites in place for the build tree
and is a no-op on the slim master (cached assets, empty payloads); Vercel still runs
it via vercel.json buildCommand.

Re-running is safe: already-slimmed entries are skipped as long as their
asset file exists and matches the pin.

    python3 tools/slim.py            # materialise assets/ + strip payloads
    python3 tools/slim.py --keep     # materialise assets/ only (test hosted mode)
"""
import base64, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
IDX_PATH = os.path.join(ROOT, 'index.html')
AST = os.path.join(ROOT, 'assets')
os.makedirs(AST, exist_ok=True)

def sha(b): return hashlib.sha256(b).hexdigest()

idx = open(IDX_PATH, encoding='utf-8').read()
m = re.search(r'(const TEXB64\s*=\s*\{)(.*?)(\n\};)', idx, re.S)
if not m:
    sys.exit('TEXB64 block not found in index.html')
block = m.group(2)
payloads = dict(re.findall(r"'([A-Za-z0-9_.\-]+)'\s*:\s*'([^']*)'", block))

keep = '--keep' in sys.argv
report, written = [], []
for e in MAN['textures']:
    k, dst = e['key'], os.path.join(AST, e['key'])
    cur = open(dst, 'rb').read() if os.path.exists(dst) else None
    if cur is not None and sha(cur) == e['sha256']:
        report.append((k, 'cached', '%d bytes' % len(cur)))
        written.append(k)
        continue
    payload = payloads.get(k, '')
    if not payload:
        if cur is None:
            sys.exit('no payload and no cached asset for %s' % k)
        continue  # already slimmed, asset verified above
    data = base64.b64decode(payload)
    if sha(data) != e['sha256']:
        sys.exit('pin mismatch for %s' % k)
    with open(dst, 'wb') as f:
        f.write(data)
    written.append(k)
    report.append((k, 'written', '%d bytes' % len(data)))

for r in report:
    print('%-28s %-8s %s' % r)

if keep:
    print('--keep: index.html untouched')
else:
    new_block = block
    for k in written:
        old = None
        em = re.search(r"('" + re.escape(k) + r"'\s*:\s*')([^']*)(')", new_block)
        if em and em.group(2):
            new_block = new_block[:em.start(2)] + new_block[em.end(2):]
    out = idx[:m.start(2)] + new_block + idx[m.end(2):]
    open(IDX_PATH, 'w', encoding='utf-8', newline='').write(out)
    a = os.path.getsize(IDX_PATH)
    n_assets = len(os.listdir(AST))
    tot = sum(os.path.getsize(os.path.join(AST, f)) for f in os.listdir(AST))
    print('index.html: %d bytes | assets/: %d files, %d bytes' % (a, n_assets, tot))