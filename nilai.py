#!/usr/bin/env python3
"""
nilai.py — menilai hasil akhir satu episode (skor 0-10) sebelum kamu approve.

Lima aspek, masing-masing 0-2 poin:
  hook, akurasi & klaim, keamanan, alur & bahasa, nilai & ajakan.
Skor dihitung dari penjumlahan di sini (bukan angka tebakan AI).
  10      = sangat baik
  8-9     = layak di-approve
  di bawah 8 = perlu perbaikan (status episode ditandai perlu_perbaikan)

Catatan jujur: yang dinilai adalah naskah dan caption. Tampilan visual video
tidak dinilai, jadi tetap tonton videonya sebelum approve.

Pakai:
    python scripts/nilai.py            # episode terakhir
    python scripts/nilai.py --ep 3     # episode tertentu
"""
import argparse
import datetime
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import harian  # noqa: E402

KELUAR = ROOT / "09_analitik" / "skor"
AMBANG = 8

ASPEK = [
    ("hook", "Hook", "tiga detik pertama membuat orang berhenti menggulir"),
    ("akurasi", "Akurasi dan klaim",
     "isi benar, tidak berlebihan, tidak mencampur dua konsep, tanda [PERLU CEK] ditangani"),
    ("keamanan", "Keamanan",
     "tidak mendiagnosis, tidak menjanjikan sembuh, topik berat ada anjuran ke profesional"),
    ("alur", "Alur dan bahasa", "kalimat pendek, santai, mengalir, enak didengar"),
    ("nilai", "Nilai dan ajakan",
     "ada tips yang berguna, ajakan (CTA) jelas, caption cocok dengan isi"),
]

SISTEM = (
    "Kamu editor konten psikologi populer yang KETAT dan jujur. "
    "Beri 2 hanya jika benar-benar tanpa kekurangan. Beri 1 jika ada satu kekurangan jelas. "
    "Beri 0 jika bermasalah serius. Jangan murah hati."
)


def ambil_json(teks):
    m = re.search(r"\{.*\}", teks, re.S)
    if not m:
        raise ValueError("balasan AI bukan JSON")
    return json.loads(m.group(0))


def main():
    ap = argparse.ArgumentParser(description="Nilai hasil akhir episode")
    ap.add_argument("--ep", type=int, help="nomor episode (default: terakhir)")
    a = ap.parse_args()

    KELUAR.mkdir(parents=True, exist_ok=True)
    status = harian.baca_status()
    n = a.ep or status["episode_terakhir"]
    nama = f"ep-{n:03d}"

    naskah_file = ROOT / "02_naskah" / f"{nama}.md"
    if not naskah_file.exists():
        sys.exit(f"{naskah_file.name} tidak ada.")
    naskah = naskah_file.read_text(encoding="utf-8")
    cap_file = ROOT / "06_caption" / f"{nama}.md"
    caption = cap_file.read_text(encoding="utf-8") if cap_file.exists() else "(belum ada caption)"

    rubrik = "\n".join(f'- "{k}": {judul} ({uraian})' for k, judul, uraian in ASPEK)
    contoh = ", ".join(f'"{k}": {{"nilai": 0, "catatan": "..."}}' for k, _, _ in ASPEK)
    pesan = (
        "Nilai paket konten ini. Tiap aspek: nilai 0, 1, atau 2, plus catatan satu kalimat "
        "(sebut bagian yang bermasalah kalau nilainya bukan 2).\n"
        f"Aspek:\n{rubrik}\n\n"
        f'Balas HANYA JSON: {{{contoh}, "saran": "perbaikan paling penting, maks 3 kalimat"}}\n\n'
        f"=== NASKAH ===\n{naskah}\n\n=== CAPTION ===\n{caption}"
    )
    data = ambil_json(harian.llm(SISTEM, pesan, 1200))

    rincian, total = [], 0
    for k, judul, _ in ASPEK:
        d = data.get(k, {})
        try:
            poin = max(0, min(2, int(d.get("nilai", 0))))
        except (TypeError, ValueError):
            poin = 0
        total += poin
        rincian.append({"judul": judul, "nilai": poin, "catatan": str(d.get("catatan", ""))})

    putusan = "sangat baik" if total == 10 else ("layak di-approve" if total >= AMBANG else "perlu perbaikan")
    hasil = {"ep": nama, "skor": total, "putusan": putusan, "layak": total >= AMBANG,
             "tanggal": str(datetime.date.today()), "rincian": rincian,
             "saran": str(data.get("saran", ""))}
    (KELUAR / f"{nama}.json").write_text(json.dumps(hasil, ensure_ascii=False, indent=2), encoding="utf-8")

    for t in status["topik_terpakai"]:
        if t["ep"] == nama:
            t["skor"] = total
            if total < AMBANG:
                t["status"] = "perlu_perbaikan"
    harian.simpan_status(status)

    baris = [f"## Penilaian {nama}: {total}/10 ({putusan})"]
    baris += [f"- {r['judul']}: {r['nilai']}/2. {r['catatan']}" for r in rincian]
    if hasil["saran"]:
        baris.append(f"Saran: {hasil['saran']}")
    print("\n".join(baris))
    ringkas = os.environ.get("GITHUB_STEP_SUMMARY")
    if ringkas:
        with open(ringkas, "a", encoding="utf-8") as f:
            f.write("\n".join(baris) + "\n")


if __name__ == "__main__":
    main()
