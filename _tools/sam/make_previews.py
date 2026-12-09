"""Animated previews of each move, for the owner, at 30 fps, for both timing sets: _tools/sam/previews/v3-default-<move>.gif
(the shipped set, within 1.6 s) and v3-expressive-<move>.gif (up to 2.4 s, pending the owner's answer). Sam on the pose
the move was made for, then the one blink that follows a move, then a moment of the still pose. Frames come from headless Chrome running the real assets/sam-live.css
and sam-live.js, stepped frame by frame; ffmpeg joins them. The GIF loops so it can be watched; Sam on the site never does.
Also: hold-rows5-320.png and hold-rows5-104.png, the 5-row checklist variant beside the approved 2-row hold pose, at
320 px and 104 px wide (new art, pending owner approval).
Run from the site root after node _tools/sam/build.js:  python3 _tools/sam/make_previews.py
Needs Python playwright and ffmpeg. Nothing goes to the network."""
import json
import os
import shutil
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FPS = 30
rig = json.load(open(os.path.join(ROOT, 'img', 'sam', 'live', 'sam-rig.json')))
css = open(os.path.join(ROOT, 'assets', 'sam-live.css')).read()
CSS_X = subprocess.run(['node', '-e', "process.stdout.write(require('./_tools/sam/build.js').build()['assets/sam-live.css'])"],
                       cwd=ROOT, env=dict(os.environ, SAM_TIMING='expressive'), capture_output=True, text=True, check=True).stdout
js = open(os.path.join(ROOT, 'assets', 'sam-live.js')).read()
OUT = os.path.join(ROOT, '_tools', 'sam', 'previews')
os.makedirs(OUT, exist_ok=True)

STEP_BLINK = '''(t) => { const el = document.querySelector('.sam-live');
  if (!/m-blinks/.test(el.className)) { el.className = 'sam-live m-blinks'; }
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); }'''
STEP = '''([move, t]) => { const el = document.querySelector('.sam-live');
  if (t === 0) SamLive.play(el, move);
  document.getAnimations().forEach(a => { a.pause(); a.currentTime = t; }); }'''

with sync_playwright() as pw:
    b = pw.chromium.launch()
    page = b.new_page(viewport={'width': 200, 'height': 260}, reduced_motion='no-preference')
    for w in (320, 104):
        cells = ''.join('<figure style="margin:0 12px;text-align:center;font:12px system-ui"><span class="sam-live" data-pose="hold" style="width:%dpx">%s</span>'
                        '<figcaption>%s</figcaption></figure>' % (w, open(os.path.join(ROOT, 'img', 'sam', 'live', f)).read(), cap)
                        for f, cap in (('sam-hold.svg', 'approved, 2 rows'), ('sam-hold-5.svg', '5 rows (new)')))
        page.set_viewport_size({'width': 2 * w + 80, 'height': int(w * 470 / 320) + 60})
        page.set_content('<style>body{margin:10px;background:#FBF7EF;display:flex}%s</style>%s' % (css, cells))
        page.screenshot(path=os.path.join(OUT, 'hold-rows5-%d.png' % w))
    page.set_viewport_size({'width': 200, 'height': 260})
    for label, set_css, set_moves in (('default', css, rig['moves']), ('expressive', CSS_X, rig['movesExpressive'])):
      for move, d in set_moves.items():
          pose = d['for'] if d['for'] in rig['poses'] else 'wave'
          svg = open(os.path.join(ROOT, 'img', 'sam', 'live', 'sam-%s.svg' % pose)).read()
          page.set_content('<style>body{margin:0;background:#FBF7EF}.sam-live{width:150px;margin:8px 25px}%s</style>'
                           '<span class="sam-live" data-pose="%s" data-ticks="2">%s</span><script>%s</script>' % (set_css, pose, svg, js))
          page.wait_for_timeout(100)
          tmp = tempfile.mkdtemp()
          blink = rig['blinks']['cycle'] if move not in ('blink', 'settle') else 0
          total = d['dur'] + blink + 300
          for i in range(int(total * FPS / 1000) + 1):
              ms = i * 1000 / FPS
              if ms <= d['dur']:
                  page.evaluate(STEP, [move, ms])
              elif blink and ms <= d['dur'] + blink:
                  page.evaluate(STEP_BLINK, ms - d['dur'])
              else:
                  page.evaluate(STEP, [move, d['dur']])
              page.screenshot(path=os.path.join(tmp, '%04d.png' % i))
          subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
                          '-vf', 'split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse=dither=none', '-loop', '0',
                          os.path.join(OUT, 'v3-%s-%s.gif' % (label, move))], check=True)
          shutil.rmtree(tmp)
          print(label, move, os.path.getsize(os.path.join(OUT, 'v3-%s-%s.gif' % (label, move))), 'bytes')
    b.close()
