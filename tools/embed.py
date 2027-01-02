#!/usr/bin/env python3
"""Regenerate the fat single-file index.html variant: fill the TEXB64 payloads
(empty on the committed slim master) from assets/, sha256-verified against
manifest.json. Inverse of tools/slim.py. Run only when you need a self-contained
copy (file:// email attachment / archive snapshot); the committed master stays slim.
"""
import base64, hashlib, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
IDX = os.path.join(ROOT, 'index.html')
AST = os.path.join(ROOT, 'assets')

def sha(b): return hashlib.sha256(b).hexdigest()

idx = open(IDX, encoding='utf-8', newline='').read()
m = re.search(r'(const TEXB64\s*=\s*\{)(.*?)(\n\};)', idx, re.S)
assert m, 'TEXB64 block not found'
block = m.group(2)
payloads = dict(re.findall(r"'([A-Za-z0-9_.\-]+)'\s*:\s*'([^']*)'", block))

new_block = block
filled = 0
for e in MAN['textures']:
    k = e['key']
    if k not in payloads:
        sys.exit('key %s missing from TEXB64 block' % k)
    data = open(os.path.join(AST, k), 'rb').read()
    if sha(data) != e['sha256']:
        sys.exit('pin mismatch for %s' % k)
    b64 = base64.b64encode(data).decode('ascii')
    em = re.search(r"('" + re.escape(k) + r"'\s*:\s*')([^']*)(')", new_block)
    assert em, 'entry %s not matchable' % k
    new_block = new_block[:em.start(2)] + b64 + new_block[em.end(2):]
    filled += 1

out = idx[:m.start(2)] + new_block + idx[m.end(2):]
open(IDX, 'w', encoding='utf-8', newline='').write(out)
print('filled %d payloads; index.html now %d bytes' % (filled, os.path.getsize(IDX)))