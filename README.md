Struktur Inti
​generate_12_videos.py: Menghasilkan 12 video .mp4 (720x1280, 30 fps) dengan tema yang sama tetapi sudut pandang, tempo suara, palet warna, dan komposisi animasi yang berbeda di tiap slot, lengkap dengan auto-retry per slot.
​.github/workflows/daily_12_videos.yml: Menjalankan produksi otomatis setiap hari sesuai jadwal cron meski HP mati, menyimpan history.json, dan mengunggah hasil .mp4 ke Artifacts.
​history.json: Menyimpan fingerprint naskah dan riwayat run harian agar tidak ada video kembar.
​Langkah Awal di GitHub
​1. Buat repositori baru lalu unggah generate_12_videos.py, history.json, dan .github/workflows/daily_12_videos.yml.
​2. Buka tab Actions -> pilih Daily 12 Unique Videos -> klik Run workflow (topic: Overthinking, count: 12) untuk pengujian pertama.
​3. Setelah selesai, unduh paket .mp4 dari bagian Artifacts pada run tersebut.
