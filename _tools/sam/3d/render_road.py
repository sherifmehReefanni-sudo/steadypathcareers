"""Draws the still picture of each stop on the home page's road: img/road/*.webp, wide and tall. They are the page wherever the live road
is not (no JavaScript, reduced motion, data saver, no graphics chip, a short window), and what shows while the live one loads.
Run from the site root, with the site's test server running (python3 _tools/site-tests/server.py 8131), after changing the road, Sam,
or how long the words of a stop are:  python3 _tools/sam/3d/render_road.py http://localhost:8131
Then give the pictures a new ?v= in index.html. The "No posted pay" stop is drawn without its number, because there the page shows the pay
of whichever sample job is picked."""
import base64
import io
import os
import sys

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
NAMES = ['1-start', '2-ask', '3-check', '4-pay', '5-documents', '6-price']
STEPS = [40, 178, 190, 40, 60, 66]  # how far into his action, in 30ths of a second
base = sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8131'
os.makedirs(os.path.join(ROOT, 'img', 'road'), exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
    for suffix, w, h, dpr in (('', 1600, 900, 1), ('-tall', 430, 860, 2)):
        ctx = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dpr, service_workers='block', color_scheme='light')
        ctx.route('**/*', lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())
        page = ctx.new_page()
        page.add_init_script('window.SAM_SOFT = true; window.SP_ROAD_HOLD = true')
        page.goto(base + '/')
        page.wait_for_function("document.documentElement.classList.contains('road-on')", timeout=60000)
        for i, (name, n) in enumerate(zip(NAMES, STEPS)):
            url = page.evaluate("""async ([i, n, dots]) => { const d = SPRoad.debug, rest = (ms) => new Promise((r) => setTimeout(r, ms));
              d.go(i); await rest(80); d.jump(i); d.step(1 / 30, false); if (i === 2) await rest(3400);
              for (let k = 0; k < n; k++) { d.step(1 / 30, false); if (k % 10 === 0) await rest(16); } return d.still(dots, i === 3); }""", [i, n, dpr])
            im = Image.open(io.BytesIO(base64.b64decode(url.split(',')[1]))).convert('RGB')
            out = os.path.join(ROOT, 'img', 'road', name + suffix + '.webp')
            im.save(out, quality=80, method=6)
            print(out, im.size, os.path.getsize(out) // 1024, 'KB')
    b.close()
