#!/usr/bin/env python3
"""Zero-dependency static server for the solar-system seed.

    python3 server.py [--root DIR] [--port N] [--host H]

Serves the seed folder with production-ish headers that file:// cannot give:
  * strong ETag (sha256, cached) + If-None-Match -> 304 revalidation
  * Cache-Control: no-cache for html/json, immutable for /assets and hashed names
  * on-the-fly gzip (memory-cached) for compressible text types over 1 KiB
  * /healthz JSON endpoint for uptime checks

Vercel later = the same folder plus a vercel.json; api/ functions slot in beside it.
"""
import argparse, gzip, hashlib, json, os, posixpath, sys, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, unquote

COMPRESSIBLE = {'.html', '.css', '.js', '.json', '.svg', '.txt', '.md', '.xml'}
IMMUTABLE_DIRS = ('/assets/', '/tex/')
TYPES = {'.html': 'text/html; charset=utf-8', '.json': 'application/json',
         '.js': 'text/javascript', '.css': 'text/css', '.md': 'text/markdown; charset=utf-8',
         '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp',
         '.svg': 'image/svg+xml', '.webm': 'video/webm', '.ico': 'image/x-icon',
         '.txt': 'text/plain; charset=utf-8'}


class Handler(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    _etag_cache = {}
    _gz_cache = {}

    def __init__(self, *a, root=None, **kw):
        self.root = os.path.abspath(root)
        super().__init__(*a, **kw)

    def guess_type(self, path):
        ext = posixpath.splitext(path)[1].lower()
        return TYPES.get(ext) or super().guess_type(path)

    def _cache(self, urlpath):
        if urlpath.startswith(IMMUTABLE_DIRS) or '-' in posixpath.basename(urlpath):
            return 'public, max-age=31536000, immutable'
        return 'no-cache'

    def _resolve(self):
        path = unquote(urlparse(self.path).path)
        if path.endswith('/'):
            path += 'index.html'
        full = os.path.normpath(os.path.join(self.root, path.lstrip('/')))
        if not (full == self.root or full.startswith(self.root + os.sep)):
            return None, None
        return path, (full if os.path.isfile(full) else None)

    def do_GET(self):
        self._send(body=True)

    def do_HEAD(self):
        self._send(body=False)

    def do_POST(self):
        # P21: receive blobs (trailer takes) from the app: POST /save?name=x.webm
        # writes into the workspace one level above the served root.
        name = 'take.webm'
        for part in urlparse(self.path).query.split('&'):
            if part.startswith('name='):
                name = os.path.basename(unquote(part[5:])) or name
        data = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        out = os.path.normpath(os.path.join(self.root, '..', name))
        with open(out, 'wb') as f:
            f.write(data)
        msg = ('%s %d bytes' % (name, len(data))).encode()
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(msg)))
        self.end_headers()
        self.wfile.write(msg)

    def do_OPTIONS(self):
        # P21b: preflight for the recorder's POST (a video/webm blob triggers one)
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def _send(self, body):
        if urlparse(self.path).path == '/healthz':
            payload = json.dumps({'ok': True, 'time': time.time()}).encode()
            self.send_response(200)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            if body:
                self.wfile.write(payload)
            return
        urlpath, full = self._resolve()
        if full is None:
            payload = b'404\n'
            self.send_response(404)
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Content-Length', str(len(payload)))
            self.end_headers()
            if body:
                self.wfile.write(payload)
            return
        st = os.stat(full)
        key = (st.st_size, st.st_mtime_ns)
        ent = self._etag_cache.get(full)
        if ent is None or ent[0] != key:
            with open(full, 'rb') as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            ent = (key, '"%s"' % digest[:32])
            self._etag_cache[full] = ent
        etag = ent[1]
        if self.headers.get('If-None-Match') == etag:
            self.send_response(304)
            self.send_header('ETag', etag)
            self.send_header('Access-Control-Allow-Origin', '*')
            self.send_header('Cache-Control', self._cache(urlpath))
            self.end_headers()
            return
        with open(full, 'rb') as f:
            data = f.read()
        enc = None
        if (posixpath.splitext(full)[1].lower() in COMPRESSIBLE and len(data) > 1024
                and 'gzip' in self.headers.get('Accept-Encoding', '')):
            gz = self._gz_cache.get(full)
            if gz is None or gz[0] != key:
                gz = (key, gzip.compress(data, 6))
                self._gz_cache[full] = gz
            data = gz[1]
            enc = 'gzip'
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', self.guess_type(full))
        self.send_header('ETag', etag)
        self.send_header('Cache-Control', self._cache(urlpath))
        self.send_header('Content-Length', str(len(data)))
        if enc:
            self.send_header('Content-Encoding', enc)
        self.send_header('Vary', 'Accept-Encoding')
        self.end_headers()
        if body:
            self.wfile.write(data)

    def log_message(self, fmt, *args):
        sys.stderr.write('%s %s\n' % (self.address_string(), fmt % args))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument('--port', type=int, default=8737)
    ap.add_argument('--host', default='127.0.0.1')
    a = ap.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port),
                              lambda *x, r=a.root: Handler(*x, root=r))
    print('serving %s on http://%s:%d  (ctrl-c to stop)' % (a.root, a.host, a.port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
