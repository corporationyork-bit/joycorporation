#!/usr/bin/env python3
import argparse
import asyncio
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import textwrap
from datetime import datetime, timezone, timedelta

import requests
from PIL import Image, ImageDraw, ImageFont

WIB = timezone(timedelta(hours=7))

THEMES = [
    ("navy_amber", (11, 29, 58), (245, 158, 11)),
    ("deep_emerald", (9, 34, 38), (46, 158, 107)),
    ("midnight_sky", (14, 24, 48), (56, 189, 248)),
    ("slate_gold", (20, 27, 45), (234, 179, 8)),
]

LOCAL_PSYCHOLOGY_BANK = [
    {
        "title": "Kenapa Kepala Sering Ramai Justru Saat Kamar Sudah Sepi?",
        "hook": "Pernah ngerasa mata sudah ngantuk, tapi kepala malah muter semua kejadian hari ini?",
        "body": "Dalam psikologi, otak yang tidak diberi jeda sepanjang hari akan meluapkan emosi tertunda saat stimulus luar menghilang. Menulis tiga hal yang selesai hari ini membantu otak menutup tab yang masih terbuka.",
        "cta": "Simpan pengingat ini untuk malam nanti.",
        "tags": "#psikologi #overthinking #kesehatanmental",
        "source": "psikologi_utama",
    },
    {
        "title": "Tanda Kamu Sebenarnya Lelah Emosional, Bukan Pemalas",
        "hook": "Susah mulai kerja padahal tugasnya kelihatan sepele?",
        "body": "Kelelahan emosional membuat sistem saraf berada di mode bertahan. Akibatnya energi mental habis sebelum kamu sempat bergerak. Mulai dari langkah paling kecil selama dua menit sering kali cukup untuk memutus kebuntuan.",
        "cta": "Pelan-pelan saja, yang penting tetap jalan.",
        "tags": "#psikologi #burnout #selfcare",
        "source": "psikologi_utama",
    },
    {
        "title": "Kenapa Orang yang Terlalu Mandiri Susah Minta Tolong?",
        "hook": "Terbiasa menyelesaikan semuanya sendirian kelihatannya kuat, tapi sering bikin sesak.",
        "body": "Hyper-independence sering terbentuk karena pengalaman masa lalu ketika mengandalkan orang lain terasa mengecewakan. Belajar berbagi beban kecil adalah tanda rasa aman, bukan kelemahan.",
        "cta": "Bagikan ke teman yang selalu bilang aku bisa sendiri.",
        "tags": "#psikologi #mindset #hubungan",
        "source": "psikologi_utama",
    },
    {
        "title": "Efek Spotlight: Orang Lain Tidak Memperhatikanmu Sebanyak Itu",
        "hook": "Pernah kepikiran seharian cuma gara-gara salah ngomong lima detik?",
        "body": "Psikologi menyebutnya Spotlight Effect. Kita cenderung melebih-lebihkan seberapa besar orang lain memperhatikan detail kecil tentang diri kita, padahal semua orang sibuk memikirkan dirinya sendiri.",
        "cta": "Tarik napas, kamu jauh lebih aman dari yang kamu kira.",
        "tags": "#psikologi #percayaDiri #edukasi",
        "source": "psikologi_utama",
    },
    {
        "title": "Kenapa Sulit Bilang Tidak Meski Hati Sudah Keberatan?",
        "hook": "Mengiyakan semua permintaan orang lain perlahan menguras batas dirimu.",
        "body": "Kebiasaan people pleasing muncul dari rasa takut ditolak atau dianggap tidak peduli. Menolak dengan tenang dan jelas justru menjaga hubungan tetap sehat tanpa menyimpan rasa kesal.",
        "cta": "Latih satu kalimat penolakan sopan hari ini.",
        "tags": "#psikologi #boundaries #pengembangandiri",
        "source": "psikologi_utama",
    },
    {
        "title": "Kebiasaan Menunda Sering Kali Soal Mengatur Emosi",
        "hook": "Prokrastinasi jarang terjadi karena kamu tidak bisa mengatur waktu.",
        "body": "Penelitian psikologi menunjukkan menunda adalah cara cepat menghindari rasa cemas, takut gagal, atau bosan saat menghadapi tugas tertentu. Pecah tugas besar menjadi bagian sepuluh menit agar otak tidak merasa terancam.",
        "cta": "Coba kerjakan sepuluh menit pertama sekarang.",
        "tags": "#psikologi #produktivitas #kebiasaan",
        "source": "psikologi_utama",
    },
    {
        "title": "Tiga Kebiasaan Kecil yang Menenangkan Sistem Saraf dalam 60 Detik",
        "hook": "Saat dada terasa sesak karena tekanan, tubuh butuh sinyal aman lebih dulu.",
        "body": "Tarik napas empat detik, tahan dua detik, lalu embuskan perlahan enam detik. Embusan napas yang lebih panjang mengaktifkan saraf parasimpatis sehingga detak jantung ikut melambat.",
        "cta": "Praktikkan tiga kali sebelum lanjut aktivitas.",
        "tags": "#psikologi #tenang #pernapasan",
        "source": "psikologi_berdekatan",
    },
    {
        "title": "Kenapa Nostalgia Sering Muncul Saat Hidup Sedang Penuh Tekanan?",
        "hook": "Tiba-tiba kangen masa lalu bukan berarti kamu gagal bergerak maju.",
        "body": "Secara psikologis, nostalgia berfungsi sebagai penyeimbang emosi ketika masa kini terasa tidak pasti. Otak memanggil kenangan hangat untuk mengingatkan bahwa kamu pernah melewati masa sulit sebelumnya.",
        "cta": "Hargai perjalananmu sampai titik ini.",
        "tags": "#psikologi #emosi #refleksi",
        "source": "psikologi_berdekatan",
    },
    {
        "title": "Beda Tenang yang Sehat dengan Memendam Masalah",
        "hook": "Terlihat sabar di luar belum tentu berarti damai di dalam.",
        "body": "Tenang yang sehat hadir setelah kamu mengakui perasaanmu dan memprosesnya. Sebaliknya, memendam emosi hanya menumpuk tekanan yang suatu saat meledak pada hal kecil.",
        "cta": "Beri ruang jujur untuk perasaanmu sendiri.",
        "tags": "#psikologi #kecerdasanemosi #mentalhealth",
        "source": "psikologi_berdekatan",
    },
    {
        "title": "Kenapa Lingkungan Sangat Mempengaruhi Pola Pikir Harianmu?",
        "hook": "Otak manusia secara alami meniru ritme orang-orang di sekitarnya.",
        "body": "Fenomena emotional contagion membuat suasana hati dan cara pandang mudah menular. Memilih lingkungan yang suportif membantu menjaga fokus dan ketahanan mental jangka panjang.",
        "cta": "Jaga lingkaran terdekatmu dengan bijak.",
        "tags": "#psikologi #lingkungan #mindset",
        "source": "psikologi_berdekatan",
    },
    {
        "title": "Cara Berhenti Menyalahkan Diri Sendiri atas Hal di Luar Kendali",
        "hook": "Tidak semua hasil yang meleset adalah bukti kamu kurang berusaha.",
        "body": "Membedakan lingkaran kendali membantu otak berhenti membuang energi pada reaksi orang lain atau keadaan yang tak bisa diubah. Fokuskan tenaga hanya pada keputusanmu berikutnya.",
        "cta": "Lepaskan yang bukan tanggung jawabmu.",
        "tags": "#psikologi #stoikisme #ketenangan",
        "source": "psikologi_utama",
    },
    {
        "title": "Kenapa Tidur Berkualitas Adalah Pondasi Kesehatan Mental?",
        "hook": "Kurang tidur membuat bagian otak pengatur emosi jauh lebih reaktif.",
        "body": "Saat tidur cukup, otak membersihkan sisa beban kognitif dan menstabilkan respons stres. Menjauhkan layar tiga puluh menit sebelum tidur memberi sinyal alami bagi tubuh untuk beristirahat.",
        "cta": "Prioritaskan jam istirahatmu malam ini.",
        "tags": "#psikologi #tidur #kesehatan",
        "source": "psikologi_berdekatan",
    },
]


def load_store(path: str) -> dict:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                data.setdefault("used_fingerprints", [])
                data.setdefault("used_base_titles", [])
                data.setdefault("runs", [])
                return data
        except Exception:
            pass
    return {"used_fingerprints": [], "used_base_titles": [], "runs": []}


def save_store(path: str, data: dict) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def make_fingerprint(seed_text: str) -> str:
    return hashlib.sha256(seed_text.encode("utf-8")).hexdigest()[:16]


def fetch_ai_script(slot: int, request_prompt: str, used_titles: set) -> dict | None:
    prompt = (
        "Buat 1 naskah video pendek edukasi psikologi berbahasa Indonesia (durasi ~20-25 detik). "
        f"Slot ke-{slot}. "
        + (f"Fokus tambahan: {request_prompt}. " if request_prompt else "")
        + "Hindari judul yang sudah dipakai: "
        + ", ".join(list(used_titles)[-15:])
        + '. Balas HANYA JSON valid dengan kunci: "title", "hook", "body", "cta", "tags".'
    )

    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
            resp = requests.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15,
            )
            if resp.ok:
                raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(raw)
                if parsed.get("title") and parsed.get("body"):
                    parsed["source"] = "psikologi_utama"
                    return parsed
        except Exception as e:
            print(f"[INFO] Gemini fallback slot {slot}: {e}")

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    if groq_key:
        try:
            resp = requests.post(
                "[https://api.groq.com/openai/v1/chat/completions](https://api.groq.com/openai/v1/chat/completions)",
                headers={"Authorization": f"Bearer {groq_key}"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
                timeout=15,
            )
            if resp.ok:
                raw = resp.json()["choices"][0]["message"]["content"]
                raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(raw)
                if parsed.get("title") and parsed.get("body"):
                    parsed["source"] = "psikologi_utama"
                    return parsed
        except Exception as e:
            print(f"[INFO] Groq fallback slot {slot}: {e}")

    return None


def pick_topic(slot: int, request_prompt: str, used_titles: set) -> dict:
    ai_item = fetch_ai_script(slot, request_prompt, used_titles)
    if ai_item and ai_item["title"] not in used_titles:
        return ai_item

    candidates = [item for item in LOCAL_PSYCHOLOGY_BANK if item["title"] not in used_titles]
    if not candidates:
        candidates = LOCAL_PSYCHOLOGY_BANK[:]
    chosen = dict(random.choice(candidates))
    if request_prompt:
        chosen["body"] = f"{chosen['body']} Fokus: {request_prompt}."
    return chosen


def get_font(size: int, bold: bool = False):
    paths = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


def render_card_image(out_png: str, topic: dict, theme_rgb: tuple, accent_rgb: tuple, slot: int) -> None:
    width, height = 720, 1280
    img = Image.new("RGB", (width, height), theme_rgb)
    draw = ImageDraw.Draw(img)

    # Panel kartu tengah
    margin = 48
    draw.rounded_rectangle(
        [margin, 140, width - margin, height - 140],
        radius=32,
        fill=(18, 33, 56),
        outline=accent_rgb,
        width=4,
    )

    tag_font = get_font(24, bold=True)
    title_font = get_font(42, bold=True)
    body_font = get_font(31, bold=False)
    cta_font = get_font(26, bold=True)

    draw.text((84, 185), f"JOY CORPORATION • PSIKOLOGI #{slot:02d}", fill=accent_rgb, font=tag_font)

    y = 250
    for line in textwrap.wrap(topic["title"], width=24)[:4]:
        draw.text((84, y), line, fill=(248, 250, 252), font=title_font)
        y += 54

    y += 24
    draw.line([(84, y), (width - 84, y)], fill=accent_rgb, width=3)
    y += 32

    full_text = f"{topic['hook']} {topic['body']}"
    for line in textwrap.wrap(full_text, width=33)[:12]:
        draw.text((84, y), line, fill=(226, 232, 240), font=body_font)
        y += 44

    y = max(y + 30, height - 260)
    for line in textwrap.wrap(topic.get("cta", ""), width=34)[:2]:
        draw.text((84, y), line, fill=accent_rgb, font=cta_font)
        y += 38

    img.save(out_png, "PNG")


async def _tts_async(text: str, out_mp3: str) -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text, voice="id-ID-ArdiNeural", rate="+5%")
    await communicate.save(out_mp3)


def generate_audio_track(narration: str, out_audio: str) -> float:
    mp3_tmp = out_audio + ".mp3"
    try:
        asyncio.run(asyncio.wait_for(_tts_async(narration, mp3_tmp), timeout=20))
        if os.path.exists(mp3_tmp) and os.path.getsize(mp3_tmp) > 1000:
            os.replace(mp3_tmp, out_audio)
            probe = subprocess.run(
                [
                    "ffprobe", "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", out_audio,
                ],
                capture_output=True,
                text=True,
                timeout=10,
            )
            dur = float(probe.stdout.strip() or "16.0")
            return max(8.0, min(35.0, dur + 0.6))
    except Exception as e:
        print(f"[INFO] TTS fallback ke audio ambient: {e}")

    # Fallback audio tenang 14 detik agar video tetap jadi cepat tanpa gagal
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "sine=frequency=220:sample_rate=44100:duration=14",
            "-af", "volume=0.04,afade=t=in:st=0:d=1,afade=t=out:st=12.5:d=1.5",
            "-c:a", "aac", "-b:a", "96k", out_audio,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=20,
    )
    return 14.0


def build_video_mp4(img_path: str, audio_path: str, duration: float, out_mp4: str) -> bool:
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-framerate", "24", "-t", f"{duration:.2f}", "-i", img_path,
        "-i", audio_path,
        "-vf", "scale=720:1280,format=yuv420p",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26",
        "-c:a", "aac", "-b:a", "96k", "-ar", "44100",
        "-shortest", "-movflags", "+faststart",
        out_mp4,
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=45)
    return os.path.exists(out_mp4) and os.path.getsize(out_mp4) > 5000


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate batch video psikologi ke asset/")
    parser.add_argument("--count", type=int, default=12, help="Jumlah video yang dibuat")
    parser.add_argument("--request-prompt", type=str, default="", help="Catatan revisi atau fokus")
    args = parser.parse_args()

    count = max(1, min(12, args.count))
    request_prompt = (args.request_prompt or "").strip()

    os.makedirs("asset", exist_ok=True)
    history_path = "history.json"
    store = load_store(history_path)

    used_fps = set(store.get("used_fingerprints", []))
    used_titles = set(store.get("used_base_titles", []))
    today_str = datetime.now(WIB).strftime("%Y-%m-%d")

    produced_videos = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx in range(1, count + 1):
            topic = pick_topic(idx, request_prompt, used_titles)
            theme_name, bg_rgb, accent_rgb = THEMES[(idx - 1) % len(THEMES)]

            raw_seed = f"{today_str}|{idx}|{topic['title']}|{random.random()}"
            fp = make_fingerprint(raw_seed)
            while fp in used_fps:
                fp = make_fingerprint(raw_seed + str(random.random()))

            filename = f"{today_str}_v{idx:02d}_{fp}.mp4"
            out_mp4 = os.path.join("asset", filename)
            img_png = os.path.join(tmpdir, f"frame_{idx}.png")
            aud_file = os.path.join(tmpdir, f"audio_{idx}.m4a")

            print(f"[{idx}/{count}] Membuat {filename} -> {topic['title']}")
            try:
                render_card_image(img_png, topic, bg_rgb, accent_rgb, idx)
                narration = f"{topic['title']}. {topic['hook']} {topic['body']} {topic.get('cta', '')}"
                dur = generate_audio_track(narration, aud_file)
                ok = build_video_mp4(img_png, aud_file, dur, out_mp4)
                if not ok:
                    print(f"[WARN] Output MP4 tidak valid pada slot {idx}")
                    continue

                used_fps.add(fp)
                used_titles.add(topic["title"])
                produced_videos.append({
                    "slot": idx,
                    "asset_path": f"asset/{filename}",
                    "file": filename,
                    "video_url": f"./asset/{filename}",
                    "title": topic["title"],
                    "description": f"{topic['hook']}\n\n{topic['body']}\n\n{topic.get('tags', '#psikologi')}",
                    "topic_source": topic.get("source", "psikologi_utama"),
                    "theme": theme_name,
                    "fingerprint": fp,
                    "review_status": "pending_review",
                })
                print(f"[OK] Tersimpan: {out_mp4} ({os.path.getsize(out_mp4)} bytes)")
            except Exception as err:
                print(f"[ERROR] Gagal membuat slot {idx}: {err}")

    if not produced_videos:
        print("[FATAL] Tidak ada file MP4 valid yang berhasil dibuat.")
        return 1

    # Gabungkan ke run hari ini jika sudah ada, atau buat run baru
    existing_run = next((r for r in store["runs"] if r.get("date") == today_str), None)
    if existing_run:
        start_slot = len(existing_run.get("videos", [])) + 1
        for offset, item in enumerate(produced_videos):
            item["slot"] = start_slot + offset
            existing_run["videos"].append(item)
        existing_run["count"] = len(existing_run["videos"])
        if request_prompt:
            existing_run["request_prompt"] = request_prompt
    else:
        store["runs"].append({
            "date": today_str,
            "category": "psikologi",
            "count": len(produced_videos),
            "request_prompt": request_prompt,
            "videos": produced_videos,
        })

    store["used_fingerprints"] = list(used_fps)[-500:]
    store["used_base_titles"] = list(used_titles)[-500:]
    save_store(history_path, store)
    print(f"[DONE] Total video baru valid: {len(produced_videos)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
