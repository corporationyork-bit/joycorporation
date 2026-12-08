import argparse
import asyncio
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 30
BASE_DIR = Path(__file__).resolve().parent
ASSET_DIR = BASE_DIR / "asset"
HISTORY_FILE = BASE_DIR / "history.json"

SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9_.-]+\.mp4$")
SAFE_SLUG_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SAFE_TAG_RE = re.compile(r"^[A-Za-z0-9._-]+$")

THEMES = [
    {"name": "navy_amber",    "bg_top": (22, 42, 74),   "bg_bot": (11, 20, 38),   "acc": (230, 126, 34),  "body": (230, 126, 34)},
    {"name": "violet_pulse",  "bg_top": (42, 31, 77),   "bg_bot": (16, 11, 36),   "acc": (167, 139, 250), "body": (139, 92, 246)},
    {"name": "teal_horizon",  "bg_top": (15, 58, 64),   "bg_bot": (7, 26, 34),    "acc": (45, 212, 191),  "body": (20, 184, 166)},
    {"name": "rose_velvet",   "bg_top": (62, 24, 52),   "bg_bot": (24, 10, 24),   "acc": (244, 114, 182), "body": (236, 72, 153)},
    {"name": "emerald_calm",  "bg_top": (16, 54, 40),   "bg_bot": (8, 23, 18),    "acc": (52, 211, 153),  "body": (16, 185, 129)},
    {"name": "indigo_gold",   "bg_top": (28, 36, 86),   "bg_bot": (11, 14, 36),   "acc": (250, 204, 21),  "body": (99, 102, 241)},
    {"name": "slate_coral",   "bg_top": (30, 41, 59),   "bg_bot": (15, 23, 42),   "acc": (251, 113, 133), "body": (244, 63, 94)},
    {"name": "cyan_midnight", "bg_top": (14, 48, 72),   "bg_bot": (6, 20, 34),    "acc": (56, 189, 248),  "body": (14, 165, 233)},
]

PSYCH_BANK = [
    (
        "Pernah Ngerasa Kepala Berisik Padahal Kamar Udah Sepi?",
        "Pas badanmu udah capek banget, pikiranmu justru muter ke mana-mana.",
        "Otakmu lagi masuk mode ruminasi—mengulang skenario tanpa nemu jalan keluar.",
        "Tarik napas pelan, lalu tulis satu hal kecil yang baru kamu cek besok pagi.",
        "Jujur aja, pasti sering banget kamu ngerasa mata udah ngantuk tapi kepala rasanya penuh sama hal-hal yang belum tentu kejadian. Kamu nggak sendirian ngerasain ini—otakmu cuma lagi berusaha melindungi kamu dengan cara yang melelahkan. #psikologi #overthinking #kesehatanmental",
        "sad",
        "swirl",
    ),
    (
        "Kenapa Kamu Sering Bilang 'Iya' Padahal Hati Menolak?",
        "Takut bikin orang kecewa sering bikin kamu mengorbankan tenagamu sendiri.",
        "Pola people pleasing bikin batas dirimu pelan-pelan bergeser demi menjaga damai.",
        "Beri jeda beberapa detik sebelum mengiyakan permintaan orang lain hari ini.",
        "Pernah nggak sih setelah bilang iya, di dalam hati kamu ngerasa berat dan nyesel sendiri? Itu tanda kamu terlalu sering menaruh rasa nyaman orang lain di atas dirimu sendiri. Pelan-pelan ya, menjaga dirimu sendiri bukan berarti kamu jahat. #peoplepleasing #psikologi #selfcare",
        "flat",
        "split",
    ),
    (
        "Udah Kerja Keras, Tapi Kok Ngerasa Belum Cukup Terus?",
        "Orang lain lihat usahamu bagus, tapi kamu ngerasa cuma kebetulan beruntung.",
        "Imposter syndrome bikin pencapaianmu terasa kecil di depan standar pribadimu.",
        "Catat tiga hal nyata yang sudah berhasil kamu selesaikan minggu ini.",
        "Kalau kamu sering ngerasa takut ketahuan nggak sehebat yang orang kira, padahal kamu sudah berjuang keras—kamu lagi ngerasain beban yang sangat manusiawi. Tarik napas dulu, lihat lagi prosesmu sejauh ini. #impostersyndrome #psikologi #pengembangandiri",
        "think",
        "spot",
    ),
    (
        "Bedanya Mikir Cari Solusi Sama Khawatir Berlebihan",
        "Satu bikin kamu melangkah, satunya lagi cuma bikin kamu capek sendiri.",
        "Khawatir berputar di dugaan buruk, sedangkan berpikir fokus pada fakta.",
        "Pisahkan mana yang beneran terjadi sekarang dan mana yang cuma bayangan.",
        "Sering kali kita ngira lagi mikirin masa depan, padahal lagi menyiksa diri lewat skenario terburuk yang belum tentu terjadi. Coba cek bedanya di video ini—semoga bikin kepalamu terasa lebih lega. #psikologi #mindset #kesehatanmental",
        "flat",
        "solo",
    ),
    (
        "Tidur Udah Cukup, Tapi Kok Badan & Pikiran Masih Berat?",
        "Ada lelah yang nggak bisa sembuh cuma dengan rebahan beberapa jam.",
        "Kelelahan emosional menumpuk saat perasaanmu terlalu lama ditahan sendiri.",
        "Kurangi dulu tuntutan harus sempurna untuk hal yang belum mendesak.",
        "Kalau kamu bangun tidur tapi rasanya kayak belum istirahat sama sekali, bisa jadi yang capek bukan cuma fisikmu—tapi hatimu yang nahan banyak hal. Izinkan dirimu melambat sebentar hari ini. #burnout #psikologi #kesehatanmental",
        "sad",
        "spot",
    ),
    (
        "Cara Bikin Batas Sehat Tanpa Bikin Kamu Ngerasa Bersalah",
        "Nolak dengan tenang itu hakmu, bukan tanda kamu nggak peduli.",
        "Batas yang jelas justru melindungi energi dan kualitas hubunganmu.",
        "Ucapkan batasanmu dengan singkat, lembut, dan tanpa perlu over-explain.",
        "Rasanya nggak enak banget ya kalau mau bilang nggak bisa tapi takut dicap nggak enakan. Padahal, batas yang sehat bikin kamu bisa hadir dengan lebih tulus. #boundaries #psikologi #relasisehat",
        "happy",
        "split",
    ),
    (
        "Kenapa Satu Kalimat Pedas Lebih Nempel Daripada Sepuluh Pujian?",
        "Padahal yang baik jauh lebih banyak, tapi yang bikin sakit justru yang diingat.",
        "Negativity bias membuat otakmu lebih peka pada ancaman dan penolakan.",
        "Sadari reaksi emosimu dulu sebelum menyimpulkan nilai dirimu.",
        "Satu komentar negatif bisa ngerusak moodmu seharian, sementara pujian sering lewat begitu aja. Itu bukan karena kamu sensitif berlebihan, tapi cara kerja otak yang perlu dipahami pelan-pelan. #psikologi #emosi #selfawareness",
        "think",
        "swirl",
    ),
    (
        "Suka Nunda-Nunda? Jangan Buru-Buru Bilang Diri Pemalas",
        "Kadang kamu bukan malas, cuma lagi kewalahan sama ekspektasimu sendiri.",
        "Takut hasil tidak sempurna sering memicu penundaan sejak langkah awal.",
        "Kerjakan versi paling kecilnya selama dua menit tanpa menuntut hasil akhir.",
        "Liat tugas numpuk lalu malah buka HP berjam-jam? Sering kali itu muncul karena kita ngerasa bebannya terlalu besar untuk dimulai. Mulai dari yang super kecil aja dulu, pelan-pelan. #produktif #psikologi #procrastination",
        "sad",
        "solo",
    ),
    (
        "Habis Scroll Layar, Kok Tiba-Tiba Ngerasa Ketinggalan Jauh?",
        "Hidup orang lain kelihatan mulus, sementara kamu ngerasa jalan di tempat.",
        "Perbandingan sosial membandingkan realitas utuhmu dengan cuplikan terbaik orang.",
        "Kembalikan fokus ke langkah kecil yang sedang kamu bangun sendiri.",
        "Nggak jarang setelah scroll beberapa menit, perasaan yang tadinya biasa aja berubah jadi minder atau gelisah. Ingat, kamu cuma melihat highlight orang lain, bukan proses hariannya. #psikologi #mindfulness #kesehatanmental",
        "flat",
        "split",
    ),
    (
        "Kepala Rasanya Penuh Kayak Kebanyakan Buka Tab?",
        "Semua mau diberesin barengan, akhirnya nggak ada yang benar-benar tuntas.",
        "Terlalu banyak pilihan dan target bikin memori kerja cepat kelelahan.",
        "Tutup dulu yang lain dan pilih satu fokus utama untuk sekarang.",
        "Kalau akhir-akhir ini kamu gampang lupa, gampang buyar, dan ngerasa dikejar banyak hal—mungkin kepalamu cuma kepenuhan tab yang belum ditutup. Pilih satu aja dulu hari ini. #fokus #psikologi #kesehatanmental",
        "think",
        "spot",
    ),
    (
        "Semakin Dilawan, Emosi Itu Kok Malah Makin Kuat?",
        "Memaksa diri buat harus kuat dan nggak boleh sedih sering bikin makin sesak.",
        "Menekan emosi tanpa mengakuinya membuat ketegangan batin bertahan lebih lama.",
        "Akui dulu rasa yang sedang muncul tanpa buru-buru menghakimi diri sendiri.",
        "Kamu nggak harus selalu kelihatan kuat atau baik-baik aja di setiap waktu. Mengakui kalau kamu lagi capek, cemas, atau sedih justru bikin beban di dadamu pelan-pelan turun. #emosi #psikologi #healing",
        "happy",
        "swirl",
    ),
    (
        "Hari Ini Nggak Produktif? Kamu Tetap Berharga kok",
        "Nilaimu sebagai manusia nggak ditentukan oleh seberapa banyak centang tugas.",
        "Pemulihan adalah bagian penting agar pikiran tetap waras dan bertahan.",
        "Beri dirimu izin istirahat secukupnya tanpa rasa bersalah yang berlebihan.",
        "Kalau hari ini kamu cuma mampu bertahan dan menyelesaikan hal-hal kecil, itu sudah cukup. Nggak apa-apa melambat hari ini supaya besok kamu punya tenaga lagi. #selfcompassion #psikologi #kesehatanmental",
        "happy",
        "solo",
    ),
]

NEAR_PSYCH_BANK = [
    (
        "Kebiasaan 2 Menit Ini Bisa Mengubah Ritme Harimu",
        "Nggak perlu langsung ubah hidup drastis—mulai dari langkah yang paling ringan.",
        "Pola kecil yang berulang membantu otak membangun rasa aman dan keteraturan.",
        "Pilih satu kebiasaan dua menit yang paling gampang kamu lakukan hari ini.",
        "Perubahan yang bertahan lama jarang datang dari semangat meledak-ledak satu hari aja. Justru dari hal kecil yang kamu ulang pelan-pelan sampai jadi bagian dari harimu. #kebiasaansehat #psikologi #pengembangandiri",
        "happy",
        "solo",
    ),
    (
        "Pas Hati Lagi Deg-Degan, Coba Cara Napas Ini Dulu",
        "Sebelum membalas pesan atau ambil keputusan, beri jeda buat tubuhmu.",
        "Napas yang lebih lambat membantu sinyal tenang bekerja pada sistem saraf.",
        "Tarik napas pelan beberapa detik lalu hembuskan perlahan sebelum merespons.",
        "Sering kan kita bereaksi terlalu cepat saat lagi kesal atau cemas, lalu setelahnya baru ngerasa kepalang? Kasih jeda napas sebentar aja bisa bikin responsmu jauh lebih tenang. #mindfulness #psikologi #kelolastres",
        "think",
        "spot",
    ),
    (
        "Susah Fokus Kerja? Cek Distraksi Kecil di Sekitarmu",
        "Satu notifikasi aja bisa bikin alur pikirmu buyar jauh lebih lama dari dugaannya.",
        "Pindah-pindah perhatian menguras energi mental lebih cepat daripada fokus satu arah.",
        "Sisihkan waktu singkat khusus untuk satu tugas tanpa gangguan notifikasi.",
        "Pernah ngerasa udah duduk lama di depan kerjaan tapi hasilnya dikit banget? Bisa jadi perhatianmu terus terpecah ke sana-sini. Coba satu fokus dulu ya. #fokus #produktivitas #psikologi",
        "flat",
        "split",
    ),
    (
        "Kenapa Obrolan Sering Salah Paham? Ini Alasannya",
        "Kadang kita berharap orang lain ngerti maksud kita tanpa sempat mengatakannya.",
        "Asumsi yang disimpan sendiri mudah memicu jarak dan salah tafsir.",
        "Sampaikan maksudmu secara jelas dan ramah sejak awal pembicaraan.",
        "Capek banget ya kalau harus nebak-nebak maksud orang, atau sebaliknya—orang salah paham karena kita nahan maksud sendiri. Komunikasi yang jelas bikin hati lebih tenang. #komunikasi #psikologi #relasi",
        "happy",
        "solo",
    ),
    (
        "Ekspektasi Terlalu Tinggi Bikin Kamu Cepat Kecewa?",
        "Bukan salahmu berharap baik, tapi realitas memang sering punya ritme sendiri.",
        "Menyesuaikan ekspektasi menjaga daya tahan mental saat rencana bergeser.",
        "Beri ruang longgar pada rencanamu supaya nggak mudah tumbang saat meleset.",
        "Kalau kamu sering ngerasa patah semangat tiap kali sesuatu nggak sesuai bayangan, coba cek lagi ekspektasimu. Menyesuaikan diri bukan menyerah, tapi menjaga dirimu tetap waras. #mindset #psikologi #pengembangandiri",
        "think",
        "swirl",
    ),
    (
        "Meja atau Layar Berantakan Bikin Pikiran Ikut Penuh?",
        "Lingkungan sekitar sering memantulkan kondisi kepala yang lagi ramai.",
        "Suasana yang lebih tertata membantu pikiran memproses hal dengan lebih ringan.",
        "Rapikan satu sudut kecil di dekatmu selama beberapa menit hari ini.",
        "Aneh tapi nyata, kadang beresin satu area kecil aja bisa bikin kepala ikut terasa lebih enteng. Nggak perlu beresin semuanya sekaligus, mulai dari satu sudut dulu. #mindfulness #psikologi #keseharian",
        "happy",
        "spot",
    ),
]


@dataclass
class SceneSpec:
    idx: int
    cap: str
    narration: str
    mood: str
    visual: str
    audio_path: Path
    duration: float


def sanitize_text(val: str, max_len: int = 400) -> str:
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(val or "")).strip()
    return cleaned[:max_len]


def safe_asset_path(filename: str) -> Path:
    name = os.path.basename(str(filename or ""))
    if not SAFE_FILENAME_RE.match(name):
        raise ValueError(f"Nama file tidak aman: {filename}")
    resolved = (ASSET_DIR / name).resolve()
    if ASSET_DIR.resolve() not in resolved.parents:
        raise ValueError("Path traversal terdeteksi pada asset/")
    return resolved


def build_video_url(filename: str) -> str:
    safe_name = os.path.basename(str(filename or ""))
    if not SAFE_FILENAME_RE.match(safe_name):
        return ""
    repo_slug = (os.getenv("REPO_SLUG") or "").strip()
    release_tag = (os.getenv("RELEASE_TAG") or "").strip()
    if SAFE_SLUG_RE.match(repo_slug) and SAFE_TAG_RE.match(release_tag):
        return f"https://github.com/{repo_slug}/releases/download/{release_tag}/{safe_name}"
    return f"./asset/{safe_name}"


def load_font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/system/fonts/Roboto-Bold.ttf" if bold else "/system/fonts/Roboto-Regular.ttf",
        "/system/fonts/DroidSans-Bold.ttf" if bold else "/system/fonts/DroidSans.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


FONT_CAP = load_font(40, bold=True)
FONT_SUB = load_font(30, bold=True)
FONT_TAG = load_font(20, bold=True)


def load_history() -> dict:
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("used_fingerprints", [])
                data.setdefault("used_base_titles", [])
                data.setdefault("runs", [])
                return data
        except Exception:
            pass
    return {"used_fingerprints": [], "used_base_titles": [], "runs": []}


def save_history(hist: dict):
    hist["used_fingerprints"] = list(dict.fromkeys(hist.get("used_fingerprints", [])))[-4000:]
    hist["used_base_titles"] = list(hist.get("used_base_titles", []))[-500:]
    hist["runs"] = hist.get("runs", [])[-60:]

    tmp_path = HISTORY_FILE.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, HISTORY_FILE)


def enhance_with_api(slot_index: int, fallback_title: str, fallback_desc: str, fallback_scenes: list, request_prompt: str = ""):
    gemini_key = (os.getenv("GEMINI_API_KEY") or "").strip()
    groq_key = (os.getenv("GROQ_API_KEY") or "").strip()
    safe_req = sanitize_text(request_prompt, max_len=140)

    prompt = (
        f"Buat 1 konten video pendek psikologi slot #{slot_index + 1} dalam bahasa Indonesia yang natural dan relate. "
        f"Fokus tambahan: {safe_req or 'tidak ada'}. "
        "Kembalikan HANYA JSON valid: "
        '{"title": "...", "description": "...", "scenes": [{"cap": "...", "narration": "..."}, {"cap": "...", "narration": "..."}, {"cap": "...", "narration": "..."}]}. '
        "Judul harus menarik rasa ingin tahu tanpa clickbait murahan; deskripsi memakai sudut pandang 'kamu' seolah pembaca merasakannya."
    )

    try:
        if gemini_key:
            resp = requests.post(
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
                headers={"x-goog-api-key": gemini_key, "Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=15,
            )
            if resp.ok:
                raw_txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
                clean = raw_txt.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(clean)
                t = sanitize_text(parsed.get("title", ""), 120)
                d = sanitize_text(parsed.get("description", ""), 420)
                sc = parsed.get("scenes") or []
                if t and d and isinstance(sc, list) and len(sc) >= 3:
                    merged = []
                    for i, (_, _, mood, vis) in enumerate(fallback_scenes):
                        item = sc[i] if isinstance(sc[i], dict) else {}
                        cap = sanitize_text(item.get("cap") or fallback_scenes[i][0], 70)
                        nar = sanitize_text(item.get("narration") or fallback_scenes[i][1], 180)
                        merged.append((cap, nar, mood, vis))
                    return t, d, merged

        if groq_key:
            resp = requests.post(
                "[https://api.groq.com/openai/v1/chat/completions](https://api.groq.com/openai/v1/chat/completions)",
                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                json={
                    "model": "llama-3.3-70b-versatile",
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.7,
                },
                timeout=15,
            )
            if resp.ok:
                raw_txt = resp.json()["choices"][0]["message"]["content"]
                clean = raw_txt.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
                parsed = json.loads(clean)
                t = sanitize_text(parsed.get("title", ""), 120)
                d = sanitize_text(parsed.get("description", ""), 420)
                sc = parsed.get("scenes") or []
                if t and d and isinstance(sc, list) and len(sc) >= 3:
                    merged = []
                    for i, (_, _, mood, vis) in enumerate(fallback_scenes):
                        item = sc[i] if isinstance(sc[i], dict) else {}
                        cap = sanitize_text(item.get("cap") or fallback_scenes[i][0], 70)
                        nar = sanitize_text(item.get("narration") or fallback_scenes[i][1], 180)
                        merged.append((cap, nar, mood, vis))
                    return t, d, merged
    except Exception:
        pass

    return fallback_title, fallback_desc, fallback_scenes


async def synth_tts_edge(text: str, out_mp3: Path, rate_str: str = "+0%", voice: str = "id-ID-GadisNeural") -> bool:
    try:
        import edge_tts
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate_str)
        await comm.save(str(out_mp3))
        return out_mp3.exists() and out_mp3.stat().st_size > 200
    except Exception:
        return False


def synth_tts_fallback(text: str, out_wav: Path) -> bool:
    words = max(1, len(text.split()))
    dur = max(2.5, min(9.5, words / 2.3 + 0.75))
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"sine=frequency=220:sample_rate=24000:duration={dur:.2f}",
        "-af", "volume=0.015",
        str(out_wav),
    ]
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return res.returncode == 0 and out_wav.exists()


def probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(media_path),
    ]
    return max(2.2, float(subprocess.check_output(cmd, text=True).strip()))


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font, max_w: int):
    words = text.split()
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if cur and (bbox[2] - bbox[0]) > max_w:
            lines.append(cur)
            cur = [w]
        else:
            cur.append(w)
    if cur:
        lines.append(cur)
    return lines, sum(len(x) for x in lines)


def draw_character(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float, body_col, mood: str, t: float, phase: float):
    bob = math.sin(t * 2.5 + phase) * 7 * scale
    stride = t * 5.2 + phase
    y0 = cy + bob

    swing = math.sin(stride) * 20 * scale
    leg_w = max(5, int(13 * scale))
    draw.line([(cx - 20 * scale, y0 - 12 * scale), (cx - 20 * scale + swing, y0 + 14 * scale)], fill=(30, 41, 59), width=leg_w)
    draw.line([(cx + 20 * scale, y0 - 12 * scale), (cx + 20 * scale - swing, y0 + 14 * scale)], fill=(30, 41, 59), width=leg_w)

    bw, bh = 112 * scale, 165 * scale
    bx0, by0 = cx - bw / 2, y0 - bh - 8 * scale
    draw.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=int(42 * scale), fill=body_col)

    arm = math.cos(stride) * 14 * scale
    arm_w = max(4, int(11 * scale))
    draw.line([(cx - 52 * scale, y0 - 140 * scale), (cx - 72 * scale, y0 - 92 * scale + arm)], fill=body_col, width=arm_w)
    draw.line([(cx + 52 * scale, y0 - 140 * scale), (cx + 72 * scale, y0 - 92 * scale - arm)], fill=body_col, width=arm_w)

    head_y = y0 - 215 * scale + math.sin(stride * 2) * 3 * scale
    hr = 46 * scale
    skin, hair = (241, 201, 165), (43, 29, 20)
    draw.ellipse([cx - hr, head_y - hr, cx + hr, head_y + hr], fill=skin)
    draw.pieslice([cx - hr - 2 * scale, head_y - hr - 6 * scale, cx + hr + 2 * scale, head_y + hr * 0.45], start=180, end=360, fill=hair)

    eye_r = max(3, int(5 * scale))
    draw.ellipse([cx - 18 * scale - eye_r, head_y - 4 * scale - eye_r, cx - 18 * scale + eye_r, head_y - 4 * scale + eye_r], fill=hair)
    draw.ellipse([cx + 18 * scale - eye_r, head_y - 4 * scale - eye_r, cx + 18 * scale + eye_r, head_y - 4 * scale + eye_r], fill=hair)

    mw = max(2, int(4 * scale))
    if mood == "happy":
        draw.arc([cx - 16 * scale, head_y + 4 * scale, cx + 16 * scale, head_y + 26 * scale], start=15, end=165, fill=hair, width=mw)
    elif mood == "sad":
        draw.arc([cx - 16 * scale, head_y + 14 * scale, cx + 16 * scale, head_y + 36 * scale], start=195, end=345, fill=hair, width=mw)
    elif mood == "think":
        draw.line([(cx - 12 * scale, head_y + 18 * scale), (cx + 14 * scale, head_y + 14 * scale)], fill=hair, width=mw)
    else:
        draw.line([(cx - 14 * scale, head_y + 18 * scale), (cx + 14 * scale, head_y + 18 * scale)], fill=hair, width=mw)


def render_frame(theme, scene: SceneSpec, total_scenes: int, local_t: float, progress: float, global_t: float, seed_offset: int) -> Image.Image:
    img = Image.new("RGB", (W, H), theme["bg_bot"])
    draw = ImageDraw.Draw(img, "RGBA")

    r1, g1, b1 = theme["bg_top"]
    r2, g2, b2 = theme["bg_bot"]
    for y in range(0, H, 4):
        k = y / H
        col = (int(r1 + (r2 - r1) * k), int(g1 + (g2 - g1) * k), int(b1 + (b2 - b1) * k), 255)
        draw.rectangle([0, y, W, y + 4], fill=col)

    for i in range(9):
        px = int(((i * 93 + seed_offset * 41) + global_t * (14 + i * 2) * (1 if i % 2 == 0 else -1)) % W)
        py = int(H - ((global_t * (18 + i * 3) + i * 145 + seed_offset * 23) % H))
        rad = 16 + (i % 3) * 11
        fill_c = (*theme["acc"], 26) if i % 2 == 0 else (255, 255, 255, 20)
        draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=fill_c)

    feet_y = 930
    cam_shift = math.sin(global_t * 1.1 + seed_offset) * (18 if scene.visual == "solo" else 8)

    if scene.visual == "spot":
        draw.polygon([(285, 310), (435, 310), (610, feet_y + 15), (110, feet_y + 15)], fill=(255, 255, 255, 30))

    if scene.visual == "split":
        draw_character(draw, 200, feet_y, 1.05, (100, 116, 139), "happy", local_t, 0.0)
        draw_character(draw, 520, feet_y, 1.05, theme["body"], scene.mood, local_t, 1.6)
    else:
        draw_character(draw, int(360 + cam_shift), feet_y, 1.48, theme["body"], scene.mood, local_t, float(seed_offset))

    if scene.visual == "swirl":
        cx, cy = 360, 430
        pts = [
            (
                cx + math.cos(a * 0.22 + local_t * 2.0 + seed_offset) * (a * 2.2 + math.sin(local_t * 2.5) * 4),
                cy + math.sin(a * 0.22 + local_t * 2.0 + seed_offset) * (a * 2.2 + math.sin(local_t * 2.5) * 4),
            )
            for a in range(85)
        ]
        if len(pts) > 1:
            draw.line(pts, fill=(*theme["acc"], 210), width=5)

    pad_x, gap = 40, 6
    bar_w = (W - pad_x * 2 - gap * (total_scenes - 1)) / total_scenes
    for i in range(total_scenes):
        x0 = int(pad_x + i * (bar_w + gap))
        x1 = int(x0 + bar_w)
        draw.rounded_rectangle([x0, 42, x1, 50], radius=4, fill=(255, 255, 255, 65))
        if i < scene.idx:
            draw.rounded_rectangle([x0, 42, x1, 50], radius=4, fill=(*theme["acc"], 255))
        elif i == scene.idx:
            cur_x1 = int(x0 + bar_w * max(0.0, min(1.0, progress)))
            if cur_x1 > x0:
                draw.rounded_rectangle([x0, 42, cur_x1, 50], radius=4, fill=(*theme["acc"], 255))

    cap_lines, _ = wrap_text(draw, scene.cap, FONT_CAP, 620)
    for li, line_words in enumerate(cap_lines[:2]):
        txt = " ".join(line_words)
        bbox = draw.textbbox((0, 0), txt, font=FONT_CAP)
        tx = (W - (bbox[2] - bbox[0])) // 2
        ty = 115 + li * 58
        draw.text((tx + 2, ty + 2), txt, font=FONT_CAP, fill=(0, 0, 0, 150))
        draw.text((tx, ty), txt, font=FONT_CAP, fill=(255, 255, 255, 255))

    draw.rounded_rectangle([36, 995, 684, 1235], radius=22, fill=(0, 0, 0, 155))
    sub_lines, total_w = wrap_text(draw, scene.narration, FONT_SUB, 588)
    revealed = min(total_w, int(total_w * max(0.0, min(1.0, progress)) + 0.99)) if progress > 0 else 0
    word_counter = 0

    for li, line_words in enumerate(sub_lines[:4]):
        cur_x = 66
        cur_y = 1032 + li * 42
        for wd in line_words:
            word_counter += 1
            if word_counter <= revealed:
                is_current = (word_counter == revealed and progress < 0.99)
                col = (*theme["acc"], 255) if is_current else (255, 255, 255, 255)
            else:
                col = (255, 255, 255, 75)
            draw.text((cur_x, cur_y), wd, font=FONT_SUB, fill=col)
            wb = draw.textbbox((0, 0), wd + " ", font=FONT_SUB)
            cur_x += (wb[2] - wb[0])

    tag = "JOY • PSIKOLOGI HARIAN"
    tb = draw.textbbox((0, 0), tag, font=FONT_TAG)
    draw.text(((W - (tb[2] - tb[0])) // 2, 1248), tag, font=FONT_TAG, fill=(*theme["acc"], 255))
    return img


def select_topic_entry(slot_index: int, date_str: str, used_base_titles: list[str]):
    recent_set = set(used_base_titles[-len(PSYCH_BANK) * 2 :])
    day_shift = sum(int(ch) for ch in date_str if ch.isdigit())

    unused_primary = [item for item in PSYCH_BANK if item[0] not in recent_set]
    if len(unused_primary) > slot_index:
        return unused_primary[slot_index], "psikologi_utama"

    near_pool = list(NEAR_PSYCH_BANK)
    for item in NEAR_PSYCH_BANK:
        t, h, c, s, d, m, v = item
        near_pool.append((f"{t} — Versi Keseharian", h, c, s, d, m, v))

    chosen = near_pool[(slot_index + day_shift) % len(near_pool)]
    return chosen, "riset_berdekatan_psikologi"


def build_unique_video_spec(slot_index: int, date_str: str, used_fps: set[str], used_base_titles: list[str], request_prompt: str = ""):
    entry, topic_source = select_topic_entry(slot_index, date_str, used_base_titles)
    base_title, hook, core, step, desc_relate, mood, vis = entry
    safe_req = sanitize_text(request_prompt, max_len=140)
    req_note = f"\n\nCatatan khusus: {safe_req}" if safe_req else ""

    for attempt in range(60):
        suffix = "" if attempt == 0 else f" ({attempt + 1})"
        title = sanitize_text(f"{base_title}{suffix}", 120)
        description = sanitize_text(f"{desc_relate}{req_note}", 450)
        scenes = [
            (sanitize_text(base_title, 70), sanitize_text(hook, 180), "flat", vis),
            ("Kenapa Ini Terasa Begitu Nyata?", sanitize_text(core, 180), mood, "swirl" if slot_index % 2 == 0 else vis),
            ("Coba Pelan-Pelan Hari Ini", sanitize_text(step, 180), "happy", "spot" if vis != "spot" else "solo"),
        ]
        title, description, scenes = enhance_with_api(slot_index, title, description, scenes, safe_req)

        fp = hashlib.sha256(
            json.dumps({"title": title, "description": description, "scenes": scenes}, ensure_ascii=False).encode("utf-8")
        ).hexdigest()[:16]

        if fp not in used_fps:
            used_fps.add(fp)
            used_base_titles.append(base_title)
            return title, description, scenes, fp, topic_source

    raise RuntimeError("Gagal menyusun judul dan deskripsi unik.")


async def render_single_video(slot_index: int, date_str: str, used_fps: set[str], used_base_titles: list[str], request_prompt: str = "") -> dict:
    theme = THEMES[(slot_index + int(date_str.replace("-", "")) % len(THEMES)) % len(THEMES)]
    title, description, raw_scenes, fp, topic_source = build_unique_video_spec(
        slot_index, date_str, used_fps, used_base_titles, request_prompt
    )
    rate_delta = -6 + ((slot_index * 3) % 13)
    rate_str = f"{rate_delta:+d}%"

    filename = f"{date_str}_v{slot_index + 1:02d}_{fp}.mp4"
    out_mp4 = safe_asset_path(filename)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        scene_specs: list[SceneSpec] = []

        for i, (cap, nar, m, v) in enumerate(raw_scenes):
            audio_file = tmp_dir / f"scene_{i:02d}.mp3"
            ok = await synth_tts_edge(nar, audio_file, rate_str=rate_str)
            if not ok:
                audio_file = tmp_dir / f"scene_{i:02d}.wav"
                synth_tts_fallback(nar, audio_file)
            dur = probe_duration(audio_file) + 0.35
            scene_specs.append(SceneSpec(i, cap, nar, m, v, audio_file, dur))

        clips = []
        global_t = 0.0
        for sc in scene_specs:
            n_frames = max(1, int(round(sc.duration * FPS)))
            clip_path = tmp_dir / f"clip_{sc.idx:02d}.mp4"
            cmd = [
                "ffmpeg", "-y",
                "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "-",
                "-i", str(sc.audio_path),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-crf", "23",
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                "-t", f"{sc.duration:.3f}",
                str(clip_path),
            ]
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                for f_idx in range(n_frames):
                    local_t = f_idx / FPS
                    progress = min(1.0, local_t / max(0.1, sc.duration - 0.25))
                    frame_img = render_frame(theme, sc, len(scene_specs), local_t, progress, global_t + local_t, slot_index + 1)
                    frame_img.save(proc.stdin, format="PNG")
            finally:
                if proc.stdin:
                    proc.stdin.close()
                rc = proc.wait()
                if rc != 0:
                    raise RuntimeError(f"FFmpeg gagal pada adegan {sc.idx} (code {rc})")

            clips.append(clip_path)
            global_t += sc.duration

        concat_txt = tmp_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p.as_posix()}'" for p in clips), encoding="utf-8")
        subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(out_mp4)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    return {
        "slot": slot_index + 1,
        "asset_path": f"asset/{filename}",
        "file": filename,
        "video_url": build_video_url(filename),
        "title": title,
        "description": description,
        "topic_source": topic_source,
        "theme": theme["name"],
        "fingerprint": fp,
        "review_status": "pending_review",
    }


async def generate_with_retry(slot_index: int, date_str: str, used_fps: set[str], used_base_titles: list[str], request_prompt: str = "", max_retries: int = 3) -> dict:
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            meta = await render_single_video(slot_index, date_str, used_fps, used_base_titles, request_prompt)
            out_path = safe_asset_path(meta["file"])
            if out_path.exists() and out_path.stat().st_size > 10_000:
                return meta
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.0)
    raise RuntimeError(f"Slot #{slot_index + 1} gagal setelah {max_retries} percobaan: {last_err}")


async def run_daily_batch(count: int = 12, request_prompt: str = ""):
    safe_count = max(1, min(12, int(count)))
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    hist = load_history()
    used_fps = set(hist.get("used_fingerprints", []))
    used_base_titles = list(hist.get("used_base_titles", []))

    items = []
    for slot in range(safe_count):
        meta = await generate_with_retry(
            slot_index=slot,
            date_str=date_str,
            used_fps=used_fps,
            used_base_titles=used_base_titles,
            request_prompt=request_prompt,
        )
        items.append(meta)
        print(f"[{slot + 1}/{safe_count}] OK ({meta['topic_source']}) -> {meta['asset_path']} | {meta['title']}")

    hist["used_fingerprints"] = list(used_fps)
    hist["used_base_titles"] = used_base_titles
    hist.setdefault("runs", []).append({
        "date": date_str,
        "category": "psikologi",
        "count": len(items),
        "request_prompt": sanitize_text(request_prompt, 140),
        "videos": items,
    })
    save_history(hist)
    return items


def main():
    parser = argparse.ArgumentParser(description="Generator 12 video psikologi harian unik ke folder asset/ dengan validasi keamanan.")
    parser.add_argument("--count", type=int, default=12, help="Target jumlah video per hari (1-12, default: 12)")
    parser.add_argument("--request-prompt", default="", help="Catatan request opsional bila diperlukan")
    args = parser.parse_args()
    asyncio.run(run_daily_batch(count=args.count, request_prompt=args.request_prompt))


if __name__ == "__main__":
    main()
