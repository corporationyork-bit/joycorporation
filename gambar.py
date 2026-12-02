#!/usr/bin/env python3
"""
gambar.py — buat gambar latar untuk tiap adegan video (Pollinations, gratis tanpa kunci).

Dijalankan otomatis setelah siapkan.mjs dan sebelum render.
Kalau ada yang gagal, video tetap dibuat (adegan itu memakai latar warna biasa).
"""
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "video" / "src" / "data" / "current.json"
PUB = ROOT / "video" / "public"
GAYA = ("minimalist flat illustration, calm warm colors, soft light, "
        "vertical composition, no text, no letters, no logos")
CADANGAN = "calm abstract scene, soft shapes representing a thought"


def prompt_inggris(teks):
    """Satu deskripsi gambar (Inggris) per adegan, ditulis oleh AI."""
    try:
        sys.path.insert(0, str(ROOT / "scripts"))
        import harian
        daftar = "\n".join(f"{i + 1}. {t}" for i, t in enumerate(teks))
        pesan = ("Untuk tiap kalimat adegan video psikologi di bawah, tulis SATU deskripsi "
                 "gambar dalam bahasa Inggris (maks 18 kata) berupa metafora visual sederhana. "
                 "Tanpa teks atau huruf di dalam gambar. "
                 f"Balas HANYA JSON array berisi {len(teks)} string.\n\n{daftar}")
        hasil = json.loads(harian.llm("Kamu penulis prompt gambar.", pesan, 1200))
        if isinstance(hasil, list) and len(hasil) == len(teks):
            return [str(h) for h in hasil]
    except (Exception, SystemExit) as e:
        print("Prompt gambar pakai cadangan:", e)
    return [CADANGAN] * len(teks)


def unduh(prompt, seed, tujuan):
    url = ("https://image.pollinations.ai/prompt/"
           + urllib.parse.quote(f"{prompt}, {GAYA}")
           + f"?width=1080&height=1920&model=flux&nologo=true&seed={seed}")
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                isi = r.read()
            if len(isi) > 5000:
                tujuan.write_bytes(isi)
                return True
        except Exception as e:
            print("Unduh gambar gagal:", e)
        time.sleep(20)
    return False


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    adegan = data.get("adegan", [])[:10]
    if not adegan:
        print("Tidak ada adegan.")
        return
    PUB.mkdir(parents=True, exist_ok=True)
    prompts = prompt_inggris([a["teks"] for a in adegan])
    berhasil = 0
    for i, (a, p) in enumerate(zip(adegan, prompts)):
        nama = f"adegan-{a['no']}.jpg"
        print(f"Gambar {i + 1}/{len(adegan)}: {p}")
        if unduh(p, 100 + a["no"], PUB / nama):
            a["gambar"] = nama
            berhasil += 1
        time.sleep(16)  # batas gratis: 1 permintaan per 15 detik
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Gambar berhasil: {berhasil}/{len(adegan)}")


if __name__ == "__main__":
    main()
