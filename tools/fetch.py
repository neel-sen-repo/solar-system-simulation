#!/usr/bin/env python3
"""Materialise assets/ from manifest.json.

For each pinned texture: download from its upstream url when one is confirmed and
the sha256 matches the pin. On drift or failure, fall back to an embedded payload
in index.html only if one is present (P44 removed the embedded payloads from the
committed master, so this is best-effort). Either way the written bytes match the
pin. assets/ is committed; fetch.py re-materialises it when pins are missing.

    python3 tools/fetch.py [--force]
"""
import base64, hashlib, json, os, re, ssl, sys, time, urllib.error, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
IDX = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
_m = re.search(r'const TEXB64\s*=\s*\{(.*?)\n\};', IDX, re.S)
TEX = dict(re.findall(r"'([A-Za-z0-9_.\-]+)'\s*:\s*'([^']+)'", _m.group(1))) if _m else {}
AST = os.path.join(ROOT, 'assets')
os.makedirs(AST, exist_ok=True)
CTX = ssl.create_default_context(); CTX.check_hostname = False; CTX.verify_mode = ssl.CERT_NONE
def sha(b): return hashlib.sha256(b).hexdigest()

force = '--force' in sys.argv
report = []
for e in MAN['textures']:
    k, dst = e['key'], os.path.join(AST, e['key'])
    cur = open(dst, 'rb').read() if os.path.exists(dst) else None
    if cur is not None and sha(cur) == e['sha256'] and not force:
        report.append((k, 'cached', '%d bytes' % len(cur))); continue
    data, how = None, ''
    if e.get('url'):
        try:
            req = urllib.request.Request(e['url'], headers={'User-Agent': 'Mozilla/5.0'})
            for attempt in range(3):
                try:
                    data = urllib.request.urlopen(req, timeout=90, context=CTX).read()
                    break
                except urllib.error.HTTPError as ex:
                    # Commons rate-limits bursts (429); back off before giving up
                    if attempt < 2 and ex.code in (429, 500, 502, 503, 504):
                        time.sleep(2 * (attempt + 1)); continue
                    raise
            time.sleep(1.0)  # politeness between upstream pulls
            how = 'upstream'
            if sha(data) != e['sha256']:
                report.append((k, 'drift', 'upstream %s != pin %s' % (sha(data)[:8], e['sha256'][:8])))
                data = None
        except Exception as ex:
            report.append((k, 'fail', '%s' % type(ex).__name__))
            data = None
    if data is None:
        if k in TEX and TEX[k]:
            data = base64.b64decode(TEX[k]); how = how or 'embedded'
            if sha(data) != e['sha256']:
                sys.exit('pin mismatch for %s' % k)
        else:
            report.append((k, 'MISSING', 'no upstream bytes and no embedded payload'))
            continue
    with open(dst, 'wb') as f:
        f.write(data)
    report.append((k, how, '%d bytes' % len(data)))

for r in report:
    print('%-28s %-8s %s' % r)
n = os.listdir(AST)
print('assets/: %d files, %d bytes' % (len(n), sum(os.path.getsize(os.path.join(AST, f)) for f in n)))
