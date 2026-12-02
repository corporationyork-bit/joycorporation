// Siapkan data video dari naskah ep-NNN + timing kata hasil vo.py.
// Pakai: node scripts/siapkan.mjs 6
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const VIDEO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const ROOT = path.resolve(VIDEO, '..');
const FPS = 30;
const EKOR = 0.6; // detik hening di akhir video
const BERHENTI = ['teks di layar', 'cek ulang', 'cek keamanan', 'sumber', 'catatan'];
const FOLDER_NASKAH = ['02_naskah', '01-naskah', '01_naskah'];

const m = (process.argv[2] ?? '').match(/\d+/);
if (!m) {
  console.error('Pakai: node scripts/siapkan.mjs 6');
  process.exit(1);
}
const nama = `ep-${String(parseInt(m[0], 10)).padStart(3, '0')}`;

const naskahPath = FOLDER_NASKAH.map((f) => path.join(ROOT, f, `${nama}.md`)).find(fs.existsSync);
const wordsPath = path.join(ROOT, '03_voiceover', `${nama}.words.json`);
const mp3Path = path.join(ROOT, '03_voiceover', `${nama}.mp3`);
for (const [label, p] of [['naskah', naskahPath], ['timing', wordsPath], ['suara', mp3Path]]) {
  if (!p || !fs.existsSync(p)) {
    console.error(`File ${label} ${nama} tidak ada. Jalankan dulu: python scripts/vo.py ${parseInt(m[0], 10)}`);
    process.exit(1);
  }
}

// Sama persis dengan aturan vo.py, tapi tiap baris = satu adegan.
function ambilBaris(teks) {
  teks = teks.replace(/\[VISUAL[^\]]*\]/gi, '');
  const out = [];
  for (const baris of teks.split(/\r?\n/)) {
    const s = baris.trim();
    if (s.startsWith('#')) {
      const isi = s.replace(/^#+/, '');
      const level = s.length - isi.length;
      if (level >= 2 && BERHENTI.some((b) => isi.trim().toLowerCase().startsWith(b))) break;
      continue;
    }
    if (!s || /^(tanggal:|visual:|- visual)/i.test(s)) continue;
    out.push(s.replace(/^(>|-|\*)\s+/, '').replace(/[*_`]/g, '').replace(/\s+/g, ' ').trim());
  }
  return out.filter(Boolean);
}

const norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, '');
const baris = ambilBaris(fs.readFileSync(naskahPath, 'utf8'));
const tokens = [];
baris.forEach((b, i) =>
  b.split(' ').forEach((t) => {
    if (norm(t)) tokens.push({t, adegan: i});
  }),
);

const rekam = JSON.parse(fs.readFileSync(wordsPath, 'utf8'));
const words = rekam.kata.filter((w) => norm(w.kata));
if (!words.length) {
  console.error('Timing kata kosong.');
  process.exit(1);
}

// Petakan token naskah -> kata TTS
let peta;
if (tokens.length === words.length) {
  peta = tokens.map((_, i) => i);
} else {
  console.warn(`Jumlah kata beda (naskah ${tokens.length}, TTS ${words.length}). Dipetakan proporsional.`);
  const kum = [];
  let c = 0;
  for (const w of words) {
    kum.push(c);
    c += norm(w.kata).length;
  }
  const totT = tokens.reduce((a, t) => a + norm(t.t).length, 0);
  let ct = 0;
  peta = tokens.map((t) => {
    const target = (ct / totT) * c;
    ct += norm(t.t).length;
    let k = 0;
    while (k + 1 < words.length && kum[k + 1] <= target) k++;
    return k;
  });
}

let prev = 0;
const timed = tokens.map((tk, i) => {
  const w = words[peta[i]];
  const mulai = Math.max(prev, w.mulai);
  prev = mulai;
  return {t: tk.t, adegan: tk.adegan, mulai, selesai: Math.max(mulai + 0.05, w.selesai)};
});

const durasiAudio = rekam.durasi_detik ?? words[words.length - 1].selesai;
const durasi = +(durasiAudio + EKOR).toFixed(3);

// Kelompokkan jadi adegan (satu baris = satu adegan), dikunci ke kata pertama.
const idxAdegan = [...new Set(timed.map((x) => x.adegan))];
const adegan = idxAdegan.map((id, n) => {
  const tk = timed.filter((x) => x.adegan === id);
  return {no: n + 1, teks: baris[id], mulai: n === 0 ? 0 : tk[0].mulai, selesai: 0, token: tk};
});
adegan.forEach((a, n) => {
  a.selesai = n + 1 < adegan.length ? adegan[n + 1].mulai : durasi;
  a.token = a.token.map(({t, mulai, selesai}) => ({
    t,
    mulai: +mulai.toFixed(3),
    selesai: +Math.min(selesai, a.selesai).toFixed(3),
  }));
  a.mulai = +a.mulai.toFixed(3);
  a.selesai = +a.selesai.toFixed(3);
});

fs.mkdirSync(path.join(VIDEO, 'public'), {recursive: true});
fs.copyFileSync(mp3Path, path.join(VIDEO, 'public', 'vo.mp3'));
fs.writeFileSync(
  path.join(VIDEO, 'src', 'data', 'current.json'),
  JSON.stringify({ep: nama, fps: FPS, durasi, adegan}, null, 2),
);
console.log(`${nama}: ${adegan.length} adegan, ${tokens.length} kata, ${durasi} dtk -> src/data/current.json`);
adegan.forEach((a) => console.log(`  adegan ${a.no}: ${a.mulai}–${a.selesai} dtk | ${a.teks}`));
