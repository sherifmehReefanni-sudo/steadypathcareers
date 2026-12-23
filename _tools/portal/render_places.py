"""Draws the still pictures behind Sam in the client portal: img/portal/place-<name>-<shape>[-eve].webp (places.src.js says what is
in them). side: the scene beside the page on a computer. band: the strip across the top on a phone. eve: dark mode.
Run from the site root:  (cd _tools/sam/3d && npm install) ; python3 _tools/portal/render_places.py
Then give portal.css a new ?v= in portal/index.html, and the pictures a new ?v= in portal.css and sw.js."""
import base64
import http.server
import io
import os
import subprocess
import sys
import tempfile
import threading
from functools import partial

from PIL import Image
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MODS = os.environ.get('SP_NODE_MODULES', os.path.join(ROOT, '_tools', 'sam', '3d', 'node_modules'))
FACE = "@font-face{font-family:%s;font-weight:%s;src:url(/assets/fonts/%s.woff2) format('woff2')}"
PAGE = '<!doctype html><title>wait</title><style>%s</style><canvas></canvas><script type="module" src="/__places.js"></script>' % ''.join(
    FACE % f for f in (('Overpass', 600, 'overpass-600'), ('Overpass', 800, 'overpass-800'), ("'Abril Fatface'", 400, 'abril-fatface')))
only = sys.argv[1:]
with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, 'places.js')
    subprocess.run([os.path.join(MODS, '.bin', 'esbuild'), os.path.join(HERE, 'places.src.js'), '--bundle', '--format=esm', '--outfile=' + out],
                   check=True, env=dict(os.environ, NODE_PATH=MODS))

    class H(http.server.SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path in ('/__places.js', '/__places'):
                body = open(out, 'rb').read() if self.path.endswith('.js') else PAGE.encode()
                self.send_response(200)
                self.send_header('Content-Type', 'text/javascript' if self.path.endswith('.js') else 'text/html')
                self.end_headers()
                self.wfile.write(body)
            else:
                super().do_GET()

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(H, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        page = b.new_page()
        page.on('pageerror', lambda e: print('ERR', e))
        page.goto('http://127.0.0.1:%d/__places' % srv.server_address[1])
        page.wait_for_function("document.title !== 'wait'", timeout=180000)
        assert page.title() == 'ready', page.title()
        for name in ('home', 'jobs', 'docs', 'iv', 'desk', 'road'):
            for shape in ('side', 'band'):
                for eve in ('', '-eve'):
                    if only and name not in only:
                        continue
                    got = page.evaluate('([n, s, e]) => drawPlace(n, s, e)', [name, shape, bool(eve)])
                    im = Image.open(io.BytesIO(base64.b64decode(got['url'].split(',')[1]))).convert('RGB')
                    f = os.path.join(ROOT, 'img', 'portal', 'place-%s-%s%s.webp' % (name, shape, eve))
                    im.save(f, quality=76, method=6)
                    print(os.path.basename(f), im.size, os.path.getsize(f) // 1024, 'KB', 'Sam %.3f' % got['tall'], 'top', im.getpixel((5, 2)), im.getpixel((im.size[0] - 5, 2)))
        b.close()
    srv.shutdown()
