"""Draws the still images of the 3D Sam with the shipped engine: img/sam/3d/sam-<pose>.webp (320 x 470). They stand in for him while the 3D view loads and wherever it does not run.
Run after build.mjs or sculpt.py: python3 _tools/sam/3d/render_stills.py [folder]   (needs Playwright and Chrome)"""
import base64, functools, http.server, os, sys, threading
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'img', 'sam', '3d')
PAGE = '''async ([pose, w, q]) => { const m = await import('/assets/sam3d.js'); window.D = window.D || await m.readParts(await fetch('/assets/sam3d.bin'));
  window.st = window.st || await m.createStage(D, { shadows: true, soft: true }); const c = document.createElement('canvas'); c.style.cssText = 'display:block;width:' + w / 2 + 'px;height:' + w / 2 * 470 / 320 + 'px'; document.body.append(c);
  const g = st.add(c, pose); g.redraw(); const f = document.createElement('canvas'); f.width = w; f.height = Math.round(w * 470 / 320); f.getContext('2d').drawImage(c, 0, 0, f.width, f.height);
  const u = f.toDataURL('image/webp', q); g.remove(); c.remove(); return u; }'''


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.makedirs(OUT, exist_ok=True)
with sync_playwright() as p:
    path = '/usr/bin/google-chrome'
    b = p.chromium.launch(executable_path=path if os.path.exists(path) else None, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    page = b.new_page(device_scale_factor=2)
    page.on('pageerror', lambda e: print('ERROR', e))
    page.goto('http://127.0.0.1:%d/img/icon-192.png' % srv.server_port)
    for name, pose, w, q in [(x, x, 320, .86) for x in 'wave cheer think check hold point rest shrug'.split()]:
        data = base64.b64decode(page.evaluate(PAGE, [pose, w, q]).split(',')[1])
        open(os.path.join(OUT, 'sam-%s.webp' % name), 'wb').write(data)
        print('sam-%s.webp' % name, len(data) // 1024, 'KB')
    b.close()
