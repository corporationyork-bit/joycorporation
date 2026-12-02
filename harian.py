#!/usr/bin/env python3
"""
harian.py — produksi 1 konten per hari, dari ide sampai video.

Urutan: pilih ide -> tulis naskah (AI) -> cek aturan -> suara (vo.py)
        -> data video -> render Remotion -> caption -> catat status.

Tidak ada posting otomatis: hasil akhir ditinjau dan diunggah manual.

Pakai:
    python scripts/harian.py                    # satu konten baru, semua tahap
    python scripts/harian.py --sampai naskah    # berhenti setelah naskah (murah)
    python scripts/harian.py --ep 6             # lanjutkan ep-006 yang sudah ada

Butuh: GEMINI_API_KEY (gratis) atau ANTHROPIC_API_KEY.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import vo  # noqa: E402  (pakai vo.ambil_narasi supaya aturan sama persis)

BANK = ROOT / "01_ide" / "bank-ide.md"
STATUS = ROOT / "status.json"
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
URUTAN = ["naskah", "suara", "video", "semua"]

LARANG = [r"kamu pasti (punya|mengidap|kena)", r"pasti sembuh", r"dijamin",
          r"100% (berhasil|sembuh)"]
TOPIK_BERAT = r"depresi|bunuh diri|menyakiti diri|self.?harm|trauma|gangguan jiwa"
ANJURAN = r"psikolog|psikiater|profesional|konselor"
PAGAR = "`" * 3  # pagar kode markdown


# ---------- AI ----------
def llm_gemini(sistem: str, pesan: str, max_tokens: int, kunci: str) -> str:
    import time
    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    isi = {"systemInstruction": {"parts": [{"text": sistem}]},
           "contents": [{"role": "user", "parts": [{"text": pesan}]}],
           "generationConfig": {"maxOutputTokens": max(max_tokens, 2000)}}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    for percobaan in range(4):
        req = urllib.request.Request(
            url, data=json.dumps(isi).encode(),
            headers={"content-type": "application/json", "x-goog-api-key": kunci})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.load(r)
            break
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "ignore")[:400]
            if e.code == 429 and percobaan < 3:
                time.sleep(45)
                continue
            sys.exit(f"Gemini error {e.code}: {detail}")
    bagian = d["candidates"][0]["content"]["parts"]
    teks = "".join(b.get("text", "") for b in bagian)
    return re.sub(r"^" + PAGAR + r"\w*\n|\n" + PAGAR + r"$", "", teks.strip())


def llm(sistem: str, pesan: str, max_tokens: int = 1500) -> str:
    gem = os.environ.get("GEMINI_API_KEY")
    if gem:
        return llm_gemini(sistem, pesan, max_tokens, gem)
    kunci = os.environ.get("ANTHROPIC_API_KEY")
    if not kunci:
        sys.exit("Isi GEMINI_API_KEY atau ANTHROPIC_API_KEY.")
    isi = {"model": MODEL, "max_tokens": max_tokens, "system": sistem,
           "messages": [{"role": "user", "content": pesan}]}
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages", data=json.dumps(isi).encode(),
        headers={"content-type": "application/json", "x-api-key": kunci,
                 "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            d = json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Anthropic error {e.code}: {e.read().decode('utf-8', 'ignore')[:400]}")
    teks = "".join(b.get("text", "") for b in d["content"] if b.get("type") == "text")
    return re.sub(r"^" + PAGAR + r"\w*\n|\n" + PAGAR + r"$", "", teks.strip())


# ---------- status & bank ide ----------
def baca_status():
    if STATUS.exists():
        return json.loads(STATUS.read_text(encoding="utf-8"))
    return {"episode_terakhir": 0, "topik_terpakai": []}


def simpan_status(s):
    STATUS.write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding="utf-8")


def baca_bank():
    baris = BANK.read_text(encoding="utf-8").splitlines()
    ide = []
    for i, b in enumerate(baris):
        if not b.strip().startswith("|"):
            continue
        sel = [c.strip() for c in b.strip().strip("|").split("|")]
        if len(sel) >= 5 and sel[0].isdigit():
            ide.append({"i": i, "no": int(sel[0]), "pilar": sel[1], "judul": sel[2],
                        "status": sel[3].lower(), "catatan": sel[4]})
    return baris, ide


def set_status_ide(no, status):
    baris, ide = baca_bank()
    for d in ide:
        if d["no"] == no:
            baris[d["i"]] = f"| {d['no']} | {d['pilar']} | {d['judul']} | {status} | {d['catatan']} |"
    BANK.write_text("\n".join(baris) + "\n", encoding="utf-8")


def tambah_ide(daftar):
    baris, ide = baca_bank()
    n = max([d["no"] for d in ide], default=0)
    for pilar, judul in daftar:
        n += 1
        baris.append(f"| {n} | {pilar} | {judul} | baru | |")
    BANK.write_text("\n".join(baris) + "\n", encoding="utf-8")


def isi_ulang_ide(terpakai):
    sistem = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    pesan = ("Buat 10 ide video psikologi sehari-hari (gaya hook, judul singkat). "
             f"Jangan ulang topik ini: {terpakai}. "
             'Balas HANYA JSON: [{"pilar": "...", "judul": "..."}]')
    data = json.loads(llm(sistem, pesan))
    tambah_ide([(d["pilar"], d["judul"]) for d in data])


def pilih_ide(status):
    pakai = {t["topik"].lower() for t in status["topik_terpakai"]}
    for _ in range(2):
        _, ide = baca_bank()
        sisa = [d for d in ide if d["judul"].lower() not in pakai]
        for target in ("siap", "baru"):
            for d in sisa:
                if d["status"] == target:
                    return d
        isi_ulang_ide(sorted(pakai))
    sys.exit("Tidak ada ide tersisa.")


# ---------- naskah ----------
def periksa(md: str):
    """Kembalikan (masalah yang bisa diperbaiki ulang, perlu_review_manusia)."""
    narasi = vo.ambil_narasi(md)
    masalah = []
    jumlah = len(narasi.split())
    if not 75 <= jumlah <= 110:
        masalah.append(f"jumlah kata narasi {jumlah}, harus 75–110")
    for pola in LARANG:
        if re.search(pola, narasi, re.I):
            masalah.append(f"memakai klaim terlarang: {pola}")
    if re.search(TOPIK_BERAT, md, re.I) and not re.search(ANJURAN, narasi, re.I):
        masalah.append("topik berat tanpa anjuran ke psikolog/profesional di narasi")
    return masalah, "[PERLU CEK]" in narasi


def tulis_naskah(ide, nomor, terpakai):
    sistem = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    nama = f"ep-{nomor:03d}"
    dasar = (
        f"Tulis naskah {nama} tentang: {ide['judul']} (pilar: {ide['pilar']}).\n"
        f"Topik yang sudah dipakai, jangan diulang: {terpakai}.\n"
        "Format Markdown PERSIS seperti ini:\n"
        f"# {nama} — <judul>\nTanggal: {datetime.date.today()} | Pilar: {ide['pilar']} | Durasi target: ±40 dtk\n\n"
        "## HOOK (0–3 dtk)\n...\n## MASALAH\n...\n## PENJELASAN\n...\n## TIPS\n...\n"
        "## PENUTUP / CTA\n...\n## Teks di layar\n...\n## Cek ulang\n(sumber dan klaim)\n\n"
        "Aturan: narasi 75–110 kata. SETIAP BARIS NARASI = SATU KALIMAT PENDEK (maks 18 kata), "
        "karena satu baris menjadi satu adegan video. Jangan pakai [VISUAL]. "
        "Jangan menyebut angka atau penelitian kecuali kamu yakin; kalau ragu, hapus atau tandai [PERLU CEK]. "
        "Bagian 'Cek ulang' mendaftar sumber/klaim. Balas hanya isi file."
    )
    pesan = dasar
    for percobaan in range(3):
        md = llm(sistem, pesan, 1800)
        masalah, review = periksa(md)
        if not masalah:
            return md, review
        print(f"Percobaan {percobaan + 1} ditolak: {'; '.join(masalah)}")
        pesan = dasar + "\n\nPerbaiki, naskah sebelumnya bermasalah: " + "; ".join(masalah)
    sys.exit("Naskah gagal lolos pemeriksaan 3x. Berhenti, perlu ditinjau manusia.")


def tulis_caption(nomor, md):
    sistem = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    pesan = ("Dari naskah ini buat caption TikTok, Instagram Reels, dan YouTube Shorts "
             "(judul + deskripsi). Santai, maks 3 kalimat, 3–5 hashtag, akhiri ajakan simpan/komen. "
             "Format: '## TikTok', '## Instagram Reels', '## YouTube Shorts'.\n\n" + md)
    out = ROOT / "06_caption" / f"ep-{nomor:03d}.md"
    out.write_text(f"# Caption ep-{nomor:03d}\n\n" + llm(sistem, pesan, 700) + "\n", encoding="utf-8")


# ---------- tahap teknis ----------
def jalankan(cmd, cwd):
    print("$", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True)


def buat_suara(n):
    jalankan([sys.executable, "scripts/vo.py", str(n)], ROOT)


def buat_video(n):
    npx = shutil.which("npx") or sys.exit("npx/Node belum ada.")
    video = ROOT / "video"
    (ROOT / "05_video" / "final").mkdir(parents=True, exist_ok=True)
    jalankan(["node", "scripts/siapkan.mjs", str(n)], video)
    jalankan([npx, "remotion", "render", "src/index.ts", "Ep",
              f"../05_video/final/ep-{n:03d}.mp4"], video)


def catat_laporan(baris):
    d = ROOT / "_otomatis" / "laporan"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{datetime.date.today()}.md").write_text("\n".join(baris) + "\n", encoding="utf-8")
    ringkas = os.environ.get("GITHUB_STEP_SUMMARY")
    if ringkas:
        with open(ringkas, "a", encoding="utf-8") as f:
            f.write("\n".join(baris) + "\n")


def set_ep_status(status, nomor, nilai):
    nama = f"ep-{nomor:03d}"
    for t in status["topik_terpakai"]:
        if t["ep"] == nama:
            t["status"] = nilai
    simpan_status(status)


def main():
    ap = argparse.ArgumentParser(description="Produksi konten harian")
    ap.add_argument("--sampai", choices=URUTAN, default="semua")
    ap.add_argument("--ep", type=int, help="lanjutkan episode yang sudah ada")
    a = ap.parse_args()
    batas = URUTAN.index(a.sampai)
    status = baca_status()
    lap = [f"# Laporan produksi {datetime.date.today()}"]

    if a.ep:
        n = a.ep
        naskah = next((ROOT / f / f"ep-{n:03d}.md" for f in ("02_naskah", "01-naskah")
                       if (ROOT / f / f"ep-{n:03d}.md").exists()), None)
        if not naskah:
            sys.exit(f"ep-{n:03d}.md tidak ada.")
        md = naskah.read_text(encoding="utf-8")
        lap.append(f"Melanjutkan ep-{n:03d}")
    else:
        ide = pilih_ide(status)
        n = status["episode_terakhir"] + 1
        terpakai = [t["topik"] for t in status["topik_terpakai"]]
        md, review = tulis_naskah(ide, n, terpakai)
        (ROOT / "02_naskah").mkdir(exist_ok=True)
        (ROOT / "02_naskah" / f"ep-{n:03d}.md").write_text(md + "\n", encoding="utf-8")
        status["episode_terakhir"] = n
        status["topik_terpakai"].append({"ep": f"ep-{n:03d}", "topik": ide["judul"],
                                         "tanggal": str(datetime.date.today()),
                                         "status": "perlu_review" if review else "naskah"})
        simpan_status(status)
        set_status_ide(ide["no"], "naskah")
        lap.append(f"ep-{n:03d}: {ide['judul']} ({len(vo.ambil_narasi(md).split())} kata)")
        if review:
            lap.append("BERHENTI: ada [PERLU CEK] di narasi. Tinjau naskah, lalu jalankan "
                       f"`python scripts/harian.py --ep {n}`.")
            catat_laporan(lap)
            print("\n".join(lap))
            return

    if batas >= 1:
        buat_suara(n)
    if batas >= 2:
        buat_video(n)
        tulis_caption(n, md)
        set_ep_status(status, n, "jadi")
        lap.append(f"Selesai: 05_video/final/ep-{n:03d}.mp4 + 06_caption/ep-{n:03d}.md. "
                   "Tinjau, lalu unggah manual.")
    catat_laporan(lap)
    print("\n".join(lap))


if __name__ == "__main__":
    main()
