# AGENTS.md — Konten Psikologi Sehari-hari

Dokumen ini aturan kerja untuk AI agent (dan manusia) yang mengelola folder ini.
Baca file ini dulu sebelum mengerjakan apa pun.

## 1. Tujuan
Membuat video pendek (30–60 detik) tentang psikologi sehari-hari, dengan bahasa santai,
mudah dipahami orang awam, untuk TikTok / Reels / YouTube Shorts.

## 2. Gaya & Bahasa
- Bahasa Indonesia santai, seperti ngobrol sama teman. Boleh "kamu", "aku", "gak", "banget".
- Kalimat pendek. Satu kalimat = satu ide.
- Tanpa istilah rumit. Kalau terpaksa pakai istilah psikologi, jelaskan dalam 1 kalimat.
- Hangat dan empatik. Jangan menggurui, jangan menghakimi.
- Detail lengkap ada di `00_panduan/gaya-bahasa.md`.

## 3. Aturan Konten (WAJIB)
- Jangan mendiagnosis. Jangan klaim "kamu pasti punya gangguan X".
- Jangan menjanjikan kesembuhan atau hasil instan.
- Jangan mengarang penelitian/statistik. Kalau tidak yakin faktanya, tulis `[PERLU CEK]`.
- Topik berat (depresi, menyakiti diri, trauma): tambahkan kalimat anjuran bicara dengan
  psikolog/orang tepercaya di akhir naskah. Jangan beri instruksi yang berbahaya.
- Konten bersifat edukasi umum, bukan pengganti terapi.

## 4. Format Video
- Durasi: 30–60 detik (sekitar 75–150 kata naskah).
- Struktur naskah:
  1. HOOK (0–3 dtk): pertanyaan/pernyataan yang bikin berhenti scroll
  2. MASALAH (3–15 dtk): situasi sehari-hari yang relate
  3. PENJELASAN (15–40 dtk): kenapa bisa begitu (psikologi sederhana)
  4. TIPS (40–55 dtk): 1–3 langkah kecil yang bisa dicoba
  5. PENUTUP/CTA (55–60 dtk): ajak simpan, komen, atau ikuti
- Rasio 9:16, teks di layar besar dan singkat.

## 5. Struktur Folder
| Folder | Isi |
|---|---|
| `00_panduan/` | Gaya bahasa, aturan format, daftar pilar konten |
| `01_ide/` | Bank ide, status tiap ide |
| `02_naskah/` | Naskah per video (`YYYY-MM-DD_judul.md`) |
| `03_voiceover/` | File suara per video |
| `04_visual/` | Daftar adegan, prompt gambar, footage |
| `05_video/mentah` & `final` | Video mentah dan hasil akhir |
| `06_caption/` | Caption + hashtag per platform |
| `07_jadwal/` | Kalender posting |
| `08_publikasi/` | Log video yang sudah tayang |
| `09_analitik/` | Catatan performa (views, retensi, komentar) |
| `_otomatis/` | Alur kerja dan prompt untuk AI |

## 6. Aturan Penamaan
- Format: `YYYY-MM-DD_judul-singkat` (huruf kecil, pakai tanda hubung).
- Satu video = nama dasar yang sama di semua folder.
  Contoh: `2026-12-05_kenapa-overthinking.md` → `.mp3` → `.mp4` → caption.

## 7. Alur Kerja Otomatis
1. **Ide** → ambil 1 ide berstatus `siap` dari `01_ide/bank-ide.md`.
2. **Naskah** → tulis pakai `_otomatis/prompt/prompt-naskah.md`, simpan di `02_naskah/`.
3. **Cek** → periksa aturan di bagian 3. Tandai `[PERLU CEK]` bila ragu.
4. **Visual** → buat daftar adegan di `04_visual/`.
5. **Voiceover & video** → hasil masuk `03_voiceover/` dan `05_video/`.
6. **Caption** → pakai `_otomatis/prompt/prompt-caption.md`, simpan di `06_caption/`.
7. **Jadwal & tayang** → catat di `07_jadwal/kalender.md` lalu `08_publikasi/log.csv`.
8. **Evaluasi** → isi `09_analitik/` seminggu setelah tayang, perbarui `bank-ide.md`.

## 8. Aturan untuk Agent
- Jangan menghapus file. Kalau perlu mengganti, buat versi baru (`_v2`).
- Selalu perbarui status di `bank-ide.md` setelah selesai satu tahap.
- Jika ada yang tidak jelas, tanyakan satu pertanyaan singkat, jangan menebak.
- Jawab dan tulis dalam Bahasa Indonesia.

## 9. Otomatis Harian
- `scripts/harian.py` memproduksi 1 konten per hari (dijalankan `.github/workflows/harian.yml`).
- Status episode dan topik terpakai dicatat di `status.json`. Jangan ulang topik yang sudah ada di sana.
- Ide diambil dari `bank-ide.md`: status `siap` dulu, lalu `baru`.
- Naskah yang berisi `[PERLU CEK]` TIDAK dirender; tunggu ditinjau manusia.
- Tidak ada posting otomatis. Video dan caption ditinjau lalu diunggah manual.
