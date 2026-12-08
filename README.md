# JOY Corporation — Otomatisasi 12 Video Harian

Sistem produksi video pendek vertikal (`720x1280`, 30 fps) otomatis berbasis **1 tema utama** dengan target **12 video per hari** yang masing-masing berbeda (sudut pandang, naskah, tempo suara, palet warna, dan animasi), lengkap dengan *auto-retry* per slot dan pelacakan riwayat anti-duplikat.

## Struktur Inti

* `generate_12_videos.py`: Menghasilkan 12 file `.mp4` siap putar per hari dari satu tema, memvariasikan sudut pandang/naskah/visual/tempo tiap slot, mensinkronkan *subtitle* dengan narasi, dan mencatat *fingerprint* ke `history.json`.
* `.github/workflows/daily_12_videos.yml`: Menjalankan produksi otomatis setiap hari sesuai jadwal *cron* meski HP mati, memperbarui `history.json`, dan mengunggah 12 file `.mp4` ke *Artifacts*.
* `history.json`: Menyimpan *fingerprint* naskah dan riwayat *run* harian agar tidak ada video kembar antar-slot maupun antar-hari.

## Langkah Awal di GitHub

1. Pastikan `generate_12_videos.py`, `history.json`, dan `.github/workflows/daily_12_videos.yml` berada di *branch* `main`.
2. Buka tab **Actions** -> pilih **Daily 12 Unique Videos** -> klik **Run workflow** (isi `topic`, misal `Overthinking`, dan `count: 12`) untuk pengujian pertama.
3. Setelah *workflow* selesai, unduh paket `.mp4` dari bagian **Artifacts** pada halaman *run* tersebut.
