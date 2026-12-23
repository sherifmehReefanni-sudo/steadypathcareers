/* Builds assets/sam3d.js (Sam's 3D drawing code with the parts of three.js it uses), assets/road.js (the home page's road), assets/sam-live.js and
   assets/sam-live.css.
   Run: npm install && node build.mjs     Then give the files that changed, and assets/sam3d.bin, a new ?v= on every page and in sw.js. */
import { build } from 'esbuild';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
await build({ entryPoints: [new URL('sam3d.src.js', import.meta.url).pathname], outfile: new URL('../../../assets/sam3d.js', import.meta.url).pathname,
  bundle: true, minify: true, format: 'esm', target: 'es2021', legalComments: 'eof', charset: 'utf8' });
/* the home page's road: Sam and three.js come from sam3d.js at run time, so only its own code is in here */
await build({ entryPoints: [new URL('road.src.js', import.meta.url).pathname], outfile: new URL('../../../assets/road.js', import.meta.url).pathname, bundle: true, minify: true, format: 'esm', target: 'es2021', legalComments: 'none', charset: 'utf8',
  banner: { js: '/* The road on the home page: built by _tools/sam/3d/build.mjs from road.src.js (read that for how it works) */' } });
for (const x of ['js', 'css']) await build({ entryPoints: [new URL('sam-live.src.' + x, import.meta.url).pathname], outfile: new URL('../../../assets/sam-live.' + x, import.meta.url).pathname, minify: true, target: x === 'js' ? 'es2020' : undefined, legalComments: 'none',
  banner: { [x]: '/* Sam live: built by _tools/sam/3d/build.mjs from sam-live.src.' + x + ' (read that for how it works) */' } });
/* what was built from what, so the site checks can tell when a source changed without a build */
const sha = (f) => createHash('sha256').update(readFileSync(new URL(f, import.meta.url))).digest('hex'), files = ['sam3d.src.js', 'road.src.js', 'digits.json', '../../../assets/road.js', 'sam-live.src.js', 'sam-live.src.css', '../../../assets/sam3d.js', '../../../assets/sam-live.js', '../../../assets/sam-live.css'];
writeFileSync(new URL('built.json', import.meta.url), JSON.stringify(Object.fromEntries(files.map((f) => [f.replace('../../../', ''), sha(f)])), null, 1) + '\n');
