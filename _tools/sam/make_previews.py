"""Animated previews of each move, for the owner: _tools/sam/previews/<move>.gif (Sam on the pose the move was made for,
then half a second of the still pose). Frames come from headless Chrome running the real assets/sam-live.css
and sam-live.js, stepped frame by frame; ffmpeg joins them. The GIF loops so it can be watched; Sam on the site never does.
Run from the site root after node _tools/sam/build.js:  python3 _tools/sam/make_previews.py
Needs Python playwright and ffmpeg. Nothing goes to the network."""
import json
import os
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FPS = 20
rig = json.load(open(os.path.join(ROOT, 'img', 'sam', 'live', 'sam-rig.json')))
css = open(os.path.join(ROOT, 'assets', 'sam-live.css')).read()
js = open(os.path.join(ROOT, 'assets', 'sam-live.js')).read()
OUT = os.path.join(ROOT, '_tools', 'sam', 'previews')
os.makedirs(OUT, exist_ok=True)

STEP = '''([move, t]) => { const el = document.querySelector('.sam-live');
  if (t === 0) SamLive.play(el, move);
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); }'''

with sync_playwright() as pw:
    b = pw.chromium.launch()
    page = b.new_page(viewport={'width': 200, 'height': 260}, reduced_motion='no-preference')
    for move, d in rig['moves'].items():
        pose = d['for'] if d['for'] in rig['poses'] else 'wave'
        svg = open(os.path.join(ROOT, 'img', 'sam', 'live', 'sam-%s.svg' % pose)).read()
        page.set_content('<style>body{margin:0;background:#FBF7EF}.sam-live{width:150px;margin:8px 25px}%s</style>'
                         '<span class="sam-live" data-pose="%s" data-ticks="2">%s</span><script>%s</script>' % (css, pose, svg, js))
        page.wait_for_timeout(100)
        tmp = tempfile.mkdtemp()
        total = d['dur'] + 500
        for i in range(int(total * FPS / 1000) + 1):
            t = min(i * 1000 / FPS, d['dur'])
            page.evaluate(STEP, [move, t])
            page.screenshot(path=os.path.join(tmp, '%04d.png' % i))
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
                        '-vf', 'split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none', '-loop', '0',
                        os.path.join(OUT, '%s.gif' % move)], check=True)
        shutil.rmtree(tmp)
        print(move, os.path.getsize(os.path.join(OUT, '%s.gif' % move)), 'bytes')
    b.close()
