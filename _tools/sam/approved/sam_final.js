/* Sam, final look (approved Nov 15, 2026). Exports the seven poses from the generator in sam2_final_source.js.
   Hair version 1 (top two points), smallest round eyes, glasses, trimmed beard joined to the mustache,
   shorter navy blazer, gold bow tie and pocket square, white cuffs, black watch on the bare left wrist,
   brown pants, blue-gold-white high-tops. Original design, no brand marks. */
const { sam2 } = require('./sam2_final_source.js');
const FINAL = { hairline2: true, hem: 318, hightop: true, mouthFix: true, hairTwo: true, roundEyes: true, bigEyes: 0.78, trouser: '#6E4D35', trouserD: '#573B28' };
const POSES = { wave: 'wave', point: 'point', cheer: 'cheer', hold: 'holdT', think: 'think', check: 'check3', rest: 'rest' };
function sam(pose = 'wave') {
  return sam2({ option: 'SAM', pose: POSES[pose], ov: FINAL })
    .replace('viewBox="0 0 320 480" width="320" height="480"', 'viewBox="0 0 320 470" width="320" height="470"');
}
module.exports = { sam, POSES: Object.keys(POSES) };
if (require.main === module) {
  const fs = require('fs'); fs.mkdirSync('out/final', { recursive: true });
  for (const p of Object.keys(POSES)) fs.writeFileSync(`out/final/sam-${p}.svg`, sam(p));
  console.log('wrote', Object.keys(POSES).length, 'svgs');
}
