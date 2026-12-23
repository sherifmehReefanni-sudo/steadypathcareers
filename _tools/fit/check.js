/* Find Your Fit static checks, run against the Find Your Fit parts of assets/portal-app.js and assets/portal-app.css (the live
   version, was fit-r35.js and fit-r35.css). Run: node _tools/fit/check.js
   1. WCAG contrast: every text color on its background is at least 4.5:1, light and evening (area colors on the page, paper and their
      tint, white on each area color, the answer buttons both ways, the small text, the job line, the share card). The drawn screens
      are measured too: _tools/site-tests/test_portal_road.py.
   2. The 30 items in the demo match fit/mini_ip_items.json (when present) and the labels are O*NET's.
   3. Required credit text is present word for word; no em dash or banned word in the fit files. */
var fs = require('fs'), path = require('path');
var ROOT = path.join(__dirname, '..', '..');
/* the text between the Find Your Fit PART heading and the next PART heading */
function fitPart(f) { var s = fs.readFileSync(path.join(ROOT, f), 'utf8'), a = s.indexOf('PART: Find Your Fit '), b = a < 0 ? -1 : s.indexOf('PART: ', a + 6); if (a < 0 || b < 0) throw new Error(f + ': Find Your Fit part not found'); return s.slice(a, b); }
/* the stylesheet's own section (assets/portal-app.css, the road look of Dec 23, 2026), and its colors: --ink and so on, light and evening */
var ALLCSS = fs.readFileSync(path.join(ROOT, 'assets/portal-app.css'), 'utf8');
var JS = fitPart('assets/portal-app.js'), CSS = (function () { var a = ALLCSS.indexOf('/* ---------- Find Your Fit ---------- */'), b = a < 0 ? -1 : ALLCSS.indexOf('/* ---------- ', a + 9); if (b < 0) throw new Error('portal-app.css: Find Your Fit section not found'); return ALLCSS.slice(a, b); })();
function tokens(sel) { var i = ALLCSS.indexOf(sel), t = {}; if (i < 0) throw new Error('colors not found: ' + sel); ALLCSS.slice(i, ALLCSS.indexOf('}', i)).replace(/--([a-z0-9-]+):(#[0-9a-fA-F]{3,6})(?=[;}]|$)/g, function (x, k, v) { t[k] = v.length === 4 ? '#' + v[1] + v[1] + v[2] + v[2] + v[3] + v[3] : v; }); return t; }
var DAY = tokens(':root{color-scheme:light'), EVE = tokens(':root[data-theme="dark"]{color-scheme:dark');
function mix(a, b, k) { return '#' + [1, 3, 5].map(function (i) { return Math.round(parseInt(a.substr(i, 2), 16) * k + parseInt(b.substr(i, 2), 16) * (1 - k)).toString(16).padStart(2, '0'); }).join(''); }
var P = 0, F = 0; function ok(c, n, i) { c ? P++ : F++; console.log((c ? 'PASS ' : 'FAIL ') + n + (c || i === undefined ? '' : '  [' + i + ']')); }
function lum(h) { h = h.replace('#', ''); return [0, 2, 4].map(function (i) { var x = parseInt(h.substr(i, 2), 16) / 255; return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4); }).reduce(function (s, x, i) { return s + x * [0.2126, 0.7152, 0.0722][i]; }, 0); }
function cr(a, b) { var x = lum(a), y = lum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); }
function need(fg, bg, what) { var r = cr(fg, bg); ok(r >= 4.5, what + ' ' + fg + ' on ' + bg + ' = ' + r.toFixed(2) + ':1', r.toFixed(2)); }
var area = {}, re = /(\w): \{ name: '(\w+)', onet: '(\w+)', line: '[^']*', c: '(#[0-9A-Fa-f]{6})', t: '(#[0-9A-Fa-f]{6})' \}/g, m;
while ((m = re.exec(JS))) area[m[1]] = { name: m[2], onet: m[3], c: m[4], t: m[5] };
ok(Object.keys(area).join('') === 'RIASEC', 'six areas read from FIT_AREA', Object.keys(area).join(''));
var WHITE = '#FFFFFF';
ok(/\[style\*="--ac"\]\{--ac-ink:color-mix\(in srgb,var\(--ac\) 30%,#f7edd8\)\}/.test(ALLCSS), 'in the evening an area\'s words are 30% its color in cream (the mix checked below)');
Object.keys(area).forEach(function (k) {
  var A = area[k];
  need(A.c, DAY.page, A.name + ' text on the page'); need(A.c, DAY.paper, A.name + ' text on white paper'); need(A.c, A.t, A.name + ' text on its tint (share card)');
  need(WHITE, A.c, 'white icon on ' + A.name); need(mix(A.c, '#f7edd8', .3), EVE.page, A.name + ' text on the page in the evening');
});
/* the five answer buttons, the chosen one, the small text and the Yes and No of a title: the page's own colors, light and evening */
[['day', DAY], ['evening', EVE]].forEach(function (x) {
  var T = x[1];
  [[T.ink, T.page, 'text and answer buttons'], [T.ink, T.soft, 'answer button under the pointer'], [T['on-navy'], T.navy, 'chosen answer, chosen No'], [T['ink-2'], T.page, 'credit and notes'], [T.ink, T.sky, 'job interest line'], [T.bad, T.page, 'error text'], [T.ok, T.page, 'saved text']]
    .forEach(function (y) { need(y[0], y[1], x[0] + ': ' + y[2]); });
});
[[WHITE, '#14713f', 'Yes chosen'], ['#17233f', '#f7b84a', 'moment badge and Start button'], ['#10213A', '#FBF6EE', 'share card credit']].forEach(function (y) { need(y[0], y[1], y[2]); });
ok(!/gradient\(/.test(CSS), 'flat colors only, so the pairs above are what is on screen');
/* items and labels */
var demo = JSON.parse(/var FIT_DEMO_ITEMS = (\[[^\]]*\])/.exec(JS)[1].replace(/'/g, '"'));
var ref = path.join(ROOT, '..', 'fit', 'mini_ip_items.json');
if (fs.existsSync(ref)) { var items = JSON.parse(fs.readFileSync(ref, 'utf8')).items; ok(demo.length === 30 && demo.every(function (t, i) { return t === items[i].text; }), 'demo items equal mini_ip_items.json word for word'); }
ok(/var FIT_SCALE = \['Strongly Dislike', 'Dislike', 'Unsure', 'Like', 'Strongly Like'\]/.test(JS), 'answer labels are O*NET\'s');
var IP = 'This page includes information from the O*NET Career Exploration Tools by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA). Used under the ';
ok(JS.split(IP).length - 1 >= 2, 'CC BY-ND credit text word for word on the page and on the share card');
ok(JS.indexOf("Steady Path Careers has modified all or some of this information. USDOL/ETA has not approved, endorsed, or tested these modifications.") >= 0 && /Database by the U\.S\. Department of Labor, Employment and Training Administration \(USDOL\/ETA\)\. Used under the <a href="https:\/\/creativecommons\.org\/licenses\/by\/4\.0\/"/.test(JS), 'Database credit with the modified notice and the CC BY 4.0 link');
ok(JS.indexOf("FIT_SHARE_LICENSE = 'https://creativecommons.org/licenses/by-nd/4.0/'") >= 0, 'share card carries the license URL');
[JS, CSS].forEach(function (src, i) {
  ok(src.indexOf('\u2014') < 0, (i ? 'css' : 'js') + ': no em dash');
  ['delve', 'tapestry', 'testament', 'realm', 'landscape', 'navigate', 'leverage', 'robust', 'seamless', 'pivotal', 'crucial', 'elevate', 'unlock', 'foster', 'embark', 'journey', 'game-changer', 'myriad', 'underscore', 'showcase', 'vibrant', 'bustling', 'meticulous', 'accurate', 'scientific', 'proven', 'different mix'].forEach(function (w) { ok(!new RegExp('\\b' + w, 'i').test(src), (i ? 'css' : 'js') + ' avoids "' + w + '"'); });
});
console.log('RESULT ' + P + ' pass ' + F + ' fail'); process.exitCode = F ? 1 : 0;
