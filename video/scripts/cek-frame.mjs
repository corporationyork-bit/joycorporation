// Ambil 6 frame (dengan garis zona aman merah) ke out/cek/.
// Pakai: npm run cek
import fs from 'node:fs';
import path from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const VIDEO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const data = JSON.parse(fs.readFileSync(path.join(VIDEO, 'src/data/current.json'), 'utf8'));
const total = Math.ceil(data.durasi * data.fps);
const frames = [0.04, 0.2, 0.4, 0.6, 0.8, 0.96].map((f) => Math.min(total - 1, Math.round(f * total)));
fs.mkdirSync(path.join(VIDEO, 'out/cek'), {recursive: true});
frames.forEach((f, i) => {
  const out = `out/cek/frame-${i + 1}-f${f}.png`;
  const r = spawnSync(
    'npx',
    ['remotion', 'still', 'src/index.ts', 'Ep', out, `--frame=${f}`, '--props={"showSafeZone":true}'],
    {cwd: VIDEO, stdio: 'inherit'},
  );
  if (r.status !== 0) process.exit(r.status ?? 1);
});
console.log('Selesai: out/cek/');
