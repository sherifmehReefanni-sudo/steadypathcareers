"""Tiny static server that serves the repo the way Cloudflare does for the parts the tests touch:
folder/ -> folder/index.html, /folder -> 308 to /folder/, rules from _redirects, headers from _headers, and 404.html for anything
missing.
Used by conftest.py when SP_BASE_URL is not set. Run by hand:  python3 _tools/site-tests/server.py 8727"""
import http.server
import os
import sys
import threading
from functools import partial

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))


def load_redirects(root=ROOT):
    rules = []
    path = os.path.join(root, '_redirects')
    if not os.path.exists(path):
        return rules
    for line in open(path, encoding='utf-8'):
        parts = line.split()
        if len(parts) >= 2 and not parts[0].startswith('#'):
            code = int(parts[2]) if len(parts) > 2 else 302
            rules.append((parts[0], parts[1], code))
    return rules


def load_headers(root=ROOT):
    """_headers as Cloudflare Pages reads it: [(pattern, [(name, value) or ('!', name)])]; '# ...' lines are comments"""
    path = os.path.join(root, '_headers')
    return load_headers_text(open(path, encoding='utf-8').read()) if os.path.exists(path) else []


def load_headers_text(text):
    rules, cur = [], None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        if line[0] in ' \t':
            t = line.strip()
            cur[1].append(('!', t[1:].strip()) if t.startswith('!') else tuple(x.strip() for x in t.split(':', 1)))
        else:
            cur = (line.strip(), [])
            rules.append(cur)
    return rules


def headers_for(rules, path):
    """every matching rule adds its headers in file order; a repeated header is joined with ', '; '! Name' drops what earlier
    rules added. Only exact paths and one trailing splat are used in this repo's _headers."""
    out = {}
    for pat, items in rules:
        if not (path == pat or (pat.endswith('*') and path.startswith(pat[:-1]))):
            continue
        for k, v in items:
            if k == '!':
                out = {n: x for n, x in out.items() if n.lower() != v.lower()}
            else:
                out[k] = out[k] + ', ' + v if k in out else v
    return out


def match_redirect(rules, path):
    for src, dst, code in rules:
        if src.endswith('/*'):
            base = src[:-2]
            if path == base or path.startswith(base + '/'):
                return dst, code
        elif path == src:
            return dst, code
    return None


class Handler(http.server.SimpleHTTPRequestHandler):
    rules = []
    header_rules = []

    def log_message(self, *a):
        pass

    def end_headers(self):
        if self.header_rules:
            for k, v in headers_for(self.header_rules, self.path.split('?', 1)[0].split('#', 1)[0]).items():
                self.send_header(k, v)
        super().end_headers()

    def _route(self):
        path = self.path.split('?', 1)[0].split('#', 1)[0]
        hit = match_redirect(self.rules, path)
        if hit:
            dst, code = hit
            if code == 200 or dst == '/404.html':  # Cloudflare rewrites or hides these
                return ('file', dst, 404 if dst == '/404.html' else 200)
            return ('redirect', dst, code)
        local = os.path.join(self.directory, path.lstrip('/'))
        if os.path.isdir(local):
            if not path.endswith('/'):
                return ('redirect', path + '/', 308)
            if os.path.exists(os.path.join(local, 'index.html')):
                return ('ok', None, 200)
            return ('file', '/404.html', 404)
        if os.path.isfile(local):
            return ('ok', None, 200)
        if os.path.isfile(local + '.html'):
            return ('file', path + '.html', 200)
        return ('file', '/404.html', 404)

    def _send_file(self, rel, code):
        f = os.path.join(self.directory, rel.lstrip('/'))
        data = open(f, 'rb').read()
        self.send_response(code)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(data)

    def _handle(self):
        kind, dst, code = self._route()
        if kind == 'redirect':
            self.send_response(code)
            self.send_header('Location', dst)
            self.end_headers()
        elif kind == 'file':
            self._send_file(dst, code)
        else:
            super().do_GET() if self.command == 'GET' else super().do_HEAD()

    def do_GET(self):
        self._handle()

    def do_HEAD(self):
        self._handle()

    def do_POST(self):  # the site has no same-origin POST endpoints; anything that tries one is a bug
        self.send_response(405)
        self.end_headers()


def start(port=0, root=ROOT):
    Handler.rules = load_redirects(root)
    Handler.header_rules = load_headers(root)
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', port), partial(Handler, directory=root))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


if __name__ == '__main__':
    s = start(int(sys.argv[1]) if len(sys.argv) > 1 else 8727)
    print('Serving %s at http://127.0.0.1:%d' % (ROOT, s.server_address[1]))
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
