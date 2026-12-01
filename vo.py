#!/usr/bin/env python3
"""
vo.py — bikin voiceover dari naskah.

Alur: ambil narasi ep-NNN (tanpa [VISUAL]) -> TTS dengan timestamp per kata
      -> samakan volume (-16 LUFS) -> simpan mp3 + timing.

Pakai:
    python scripts/vo.py 6
    python scripts/vo.py ep-006 --voice id-ID-GadisNeural --rate +5%

Hasil (di 03_voiceover/):
    ep-006.mp3          suara, volume sudah rata
    ep-006.words.json   timing per kata (detik)

Butuh:  pip install edge-tts   dan   ffmpeg
(Termux: pkg install python ffmpeg && pip install edge-tts)
"""
import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FOLDER_NASKAH = ["02_naskah", "01-naskah", "01_naskah"]
FOLDER_OUT = ROOT / "03_voiceover"
# Judul bagian (##) yang BUKAN narasi: pembacaan berhenti di sini.
BERHENTI = ("teks di layar", "cek ulang", "cek keamanan", "sumber", "catatan")


def cari_naskah(ep: int) -> Path:
    nama = f"ep-{ep:03d}.md"
    for folder in FOLDER_NASKAH:
        p = ROOT / folder / nama
        if p.exists():
            return p
    sys.exit(f"Naskah {nama} tidak ketemu di: {', '.join(FOLDER_NASKAH)}")


def ambil_narasi(teks: str) -> str:
    """Buang [VISUAL ...], judul, metadata, dan bagian non-narasi."""
    teks = re.sub(r"\[VISUAL[^\]]*\]", "", teks, flags=re.I)  # bisa multi-baris
    hasil = []
    for baris in teks.splitlines():
        s = baris.strip()
        if s.startswith("#"):
            level = len(s) - len(s.lstrip("#"))
            judul = s.lstrip("#").strip().lower()
            if level >= 2 and judul.startswith(BERHENTI):
                break
            continue  # judul lain dilewati
        if not s or s.lower().startswith(("tanggal:", "visual:", "- visual")):
            continue
        s = re.sub(r"^(>|-|\*)\s+", "", s)       # penanda daftar/kutipan
        s = re.sub(r"[*_`]", "", s)               # markdown tebal/miring/kode
        hasil.append(s)
    return re.sub(r"\s+", " ", " ".join(hasil)).strip()


async def sintesis(narasi, voice, rate, tmp_mp3):
    try:
        import edge_tts
    except ImportError:
        sys.exit("Belum terpasang. Jalankan: pip install edge-tts")
    try:
        com = edge_tts.Communicate(narasi, voice, rate=rate, boundary="WordBoundary")
    except TypeError:  # edge-tts versi lama: WordBoundary sudah bawaan
        com = edge_tts.Communicate(narasi, voice, rate=rate)
    kata = []
    with open(tmp_mp3, "wb") as f:
        async for ev in com.stream():
            if ev["type"] == "audio":
                f.write(ev["data"])
            elif ev["type"] == "WordBoundary":
                mulai = ev["offset"] / 1e7          # satuan 100 nanodetik -> detik
                selesai = (ev["offset"] + ev["duration"]) / 1e7
                kata.append({"kata": ev["text"],
                             "mulai": round(mulai, 3),
                             "selesai": round(selesai, 3)})
    return kata


def samakan_volume(src: Path, dst: Path, lufs: float):
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg belum ada. Termux: pkg install ffmpeg")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src),
           "-af", f"loudnorm=I={lufs}:TP=-1.5:LRA=11",
           "-ar", "44100", "-b:a", "192k", str(dst)]
    if subprocess.run(cmd).returncode != 0:
        sys.exit("ffmpeg gagal menyamakan volume.")


def durasi_file(mp3: Path):
    if not shutil.which("ffprobe"):
        return None
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0", str(mp3)],
                       capture_output=True, text=True)
    try:
        return round(float(r.stdout.strip()), 2)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser(description="Voiceover dari naskah ep-NNN")
    ap.add_argument("ep", help="nomor episode, contoh: 6 atau ep-006")
    ap.add_argument("--voice", default="id-ID-ArdiNeural",
                    help="suara (id-ID-ArdiNeural pria, id-ID-GadisNeural wanita)")
    ap.add_argument("--rate", default="+0%", help="kecepatan, contoh +10%% atau -5%%")
    ap.add_argument("--lufs", type=float, default=-16.0, help="target volume (default -16)")
    ap.add_argument("--cetak-narasi", action="store_true",
                    help="hanya tampilkan narasi yang akan dibaca, tanpa TTS")
    a = ap.parse_args()

    m = re.search(r"\d+", a.ep)
    if not m:
        sys.exit("Nomor episode tidak valid.")
    ep = int(m.group())
    naskah = cari_naskah(ep)
    narasi = ambil_narasi(naskah.read_text(encoding="utf-8"))
    jumlah = len(narasi.split())
    print(f"Naskah : {naskah.relative_to(ROOT)}  ({jumlah} kata)")
    if a.cetak_narasi:
        print(narasi)
        return
    if not narasi:
        sys.exit("Narasi kosong.")
    if not 75 <= jumlah <= 110:
        print(f"Peringatan: {jumlah} kata, di luar target 75–110.")

    FOLDER_OUT.mkdir(exist_ok=True)
    nama = f"ep-{ep:03d}"
    out_mp3 = FOLDER_OUT / f"{nama}.mp3"
    out_json = FOLDER_OUT / f"{nama}.words.json"

    with tempfile.TemporaryDirectory() as tmp:
        mentah = Path(tmp) / "mentah.mp3"
        kata = asyncio.run(sintesis(narasi, a.voice, a.rate, mentah))
        if not kata:
            print("Peringatan: tidak ada timing kata dari TTS.")
        samakan_volume(mentah, out_mp3, a.lufs)

    durasi = durasi_file(out_mp3) or (kata[-1]["selesai"] if kata else None)
    out_json.write_text(json.dumps(
        {"ep": nama, "suara": a.voice, "kecepatan": a.rate,
         "target_lufs": a.lufs, "durasi_detik": durasi, "kata": kata},
        ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Suara  : {out_mp3.relative_to(ROOT)}")
    print(f"Timing : {out_json.relative_to(ROOT)}  ({len(kata)} kata)")
    if durasi:
        print(f"Durasi : {durasi} dtk")
        if durasi > 60:
            print("Peringatan: lebih dari 60 detik.")


if __name__ == "__main__":
    main()
