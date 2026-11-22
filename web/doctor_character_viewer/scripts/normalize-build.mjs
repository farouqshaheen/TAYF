import { readdir, readFile, unlink, writeFile } from 'node:fs/promises';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const scriptDir = dirname(fileURLToPath(import.meta.url));
const outDir = resolve(scriptDir, '../../../static/doctor_character');
const assetsDir = resolve(outDir, 'assets');
const html = await readFile(resolve(outDir, 'index.html'), 'utf8');

for (const name of await readdir(assetsDir)) {
  if (!/^doctor-(viewer|style|chunk)/.test(name)) continue;
  const path = resolve(assetsDir, name);
  if (!html.includes(`assets/${name}`)) {
    await unlink(path); // stale bundle from an older build
    continue;
  }
  if (name.endsWith('.js')) {
    const bundle = await readFile(path, 'utf8');
    const normalized = bundle.replace(/[\t ]+$/gm, '').replace(/^ +(?=\t)/gm, '');
    if (normalized !== bundle) await writeFile(path, normalized);
  }
}
