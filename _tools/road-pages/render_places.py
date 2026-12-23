"""Draws the still picture at the top of every page except the home page: img/road/places/<name>.webp, and <name>-dark.webp for the
evening. Run from anywhere after changing places.js:  python3 _tools/road-pages/render_places.py [name ...]   (needs Playwright; no
graphics chip needed, a few seconds a picture). Then give road-pages.css a new VERSION in _tools/road_pages.py and run that."""
import base64, functools, http.server, io, os, sys, threading
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'img', 'road', 'places')
W, H = 2040, 600  # 3.4 to 1: road-pages.css counts on this shape (--shape)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.makedirs(OUT, exist_ok=True)
FONTS = ''.join("@font-face{font-family:%s;font-weight:%d;src:url(/assets/fonts/%s.woff2)}" % f for f in (("Overpass", 600, 'overpass-600'), ("Overpass", 800, 'overpass-800'), ("'Abril Fatface'", 400, 'abril-fatface')))
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    names = sys.argv[1:]
    todo = None
    while todo is None or todo:
        page = b.new_page()  # a fresh page every few pictures, so the drawing contexts are given back
        page.on('pageerror', lambda e: print('ERROR', e))
        page.goto('http://127.0.0.1:%d/img/icon-192.png' % srv.server_port)
        page.add_style_tag(content=FONTS)
        info = page.evaluate("async ([w, h]) => { const m = await import('/_tools/road-pages/places.js'); window.st = await m.studio(w, h); return { names: st.names }; }", [W, H])
        if todo is None:
            todo = [(n, m) for n in (names or info['names']) for m in ('light', 'dark')]
        for n, m in todo[:6]:
            url = page.evaluate("([n, m]) => { document.querySelector('canvas') || document.body.append(document.createElement('canvas')); return st.draw(n, m); }", [n, m])
            im = Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')
            f = os.path.join(OUT, n + ('-dark' if m == 'dark' else '') + '.webp')
            im.save(f, quality=80, method=6)
            print(f, os.path.getsize(f) // 1024, 'KB', '#%02x%02x%02x' % im.getpixel((20, 1)))
        todo = todo[6:]
        page.close()
    b.close()
