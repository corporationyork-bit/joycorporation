import argparse
import asyncio
import hashlib
import json
import math
import os
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 30
BASE_DIR = Path(__file__).resolve().parent
OUT_DIR = BASE_DIR / "output_videos"
HISTORY_FILE = BASE_DIR / "history.json"
META_FILE = BASE_DIR / "metadata_harian.json"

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

# Format tiap item: (judul, hook, inti pembahasan, langkah praktis, mood, visual)
PSYCH_BANK = [
    ("Kenapa Malam Hari Pikiran Malah Ramai?", "Saat kepala ingin rehat, pikiran sering memutar ulang banyak hal.", "Ruminasi membuat otak mengulang kejadian tanpa menghasilkan solusi.", "Beri jeda napas dan tulis satu hal yang perlu dicek besok.", "sad", "swirl"),
    ("Tanda Kamu Sedang People Pleasing", "Bilang iya padahal hati menolak sering bikin energi cepat habis.", "Takut mengecewakan orang lain membuat batas diri ikut tergeser.", "Latih kalimat jeda sopan sebelum memberi komitmen baru.", "flat", "split"),
    ("Mengenal Imposter Syndrome Saat Berkarya", "Merasa hasil kerja belum cukup meski orang lain menilai baik.", "Standar terlalu tinggi membuat pencapaian kecil luput disadari.", "Catat tiga bukti proses yang sudah benar-benar kamu jalani.", "think", "spot"),
    ("Beda Berpikir Solutif dan Khawatir", "Khawatir berputar di cemas, berpikir fokus pada langkah nyata.", "Mencampur keduanya bikin kepala penuh tanpa arah gerak.", "Pisahkan fakta saat ini dari dugaan masa depan.", "flat", "solo"),
    ("Lelah Mental Bukan Sekadar Kurang Tidur", "Capek batin terasa berat meski jam tidur sudah cukup.", "Beban emosi yang ditahan lama menguras daya fokus harian.", "Kurangi tuntutan sempurna untuk hal-hal yang belum mendesak.", "sad", "spot"),
    ("Cara Menjaga Batas Sehat Tanpa Rasa Bersalah", "Batasan yang jelas menjaga hubungan tetap sehat dalam jangka panjang.", "Menjaga diri sendiri bukan berarti bersikap dingin atau egois.", "Sampaikan kebutuhanmu dengan tenang, singkat, dan jujur.", "happy", "split"),
    ("Kenapa Otak Lebih Fokus pada Hal Negatif?", "Satu kritik sering terasa lebih tajam daripada banyak pujian.", "Otak secara alami lebih waspada terhadap potensi ancaman.", "Sadari pola tersebut lalu nilai situasi secara proporsional.", "think", "swirl"),
    ("Jebakan Menunda Karena Takut Gagal", "Menunda sering bukan malas, melainkan takut hasil tak sesuai.", "Tekanan ekspektasi membuat langkah pertama terasa berat.", "Mulai dari versi paling sederhana selama dua menit saja.", "sad", "solo"),
    ("Dampak Perbandingan Sosial di Layar", "Melihat cuplikan hidup orang lain mudah memicu rasa tertinggal.", "Kita membandingkan realitas penuh kita dengan potongan terbaik orang lain.", "Arahkan ukuran progres ke perkembangan dirimu sendiri.", "flat", "split"),
    ("Saat Pikiran Terlalu Banyak Membuka Tab", "Terlalu banyak target sekaligus bikin fokus terpecah ke mana-mana.", "Memori kerja cepat jenuh saat memproses terlalu banyak opsi.", "Pilih satu prioritas utama untuk diselesaikan lebih dulu.", "think", "spot"),
    ("Belajar Menerima Emosi Tanpa Melawannya", "Menekan emosi sering membuatnya muncul kembali lebih kuat.", "Mengenali rasa cemas atau kesal membantu menurunkan tensinya.", "Beri nama pada perasaanmu tanpa buru-buru menghakiminya.", "happy", "swirl"),
    ("Pulih Pelan-Pelan Setelah Hari yang Berat", "Tidak setiap hari harus produktif maksimal untuk tetap berharga.", "Waktu pemulihan memberi ruang bagi pikiran untuk kembali jernih.", "Izinkan diri beristirahat secukupnya sebelum mulai lagi.", "happy", "solo"),
]

# Topik berdekatan dengan psikologi (otomatis dipakai bila bank psikologi utama mentok / habis variasi)
NEAR_PSYCH_BANK = [
    ("Kebiasaan Kecil yang Membentuk Hari", "Perubahan besar sering lahir dari kebiasaan kecil yang konsisten.", "Otak menyukai pola berulang yang ringan untuk menekan beban keputusan.", "Mulai satu kebiasaan mikro selama dua menit setelah bangun atau tidur.", "happy", "solo"),
    ("Seni Menarik Napas Saat Tertekan", "Jeda napas singkat membantu menenangkan respons tubuh yang terburu-buru.", "Tubuh dan pikiran saling memengaruhi; napas lambat mengirim sinyal aman.", "Tarik napas pelan empat detik lalu hembuskan perlahan sebelum membalas.", "think", "spot"),
    ("Mengatur Fokus di Tengah Distraksi", "Notifikasi dan tugas bertumpuk membuat perhatian mudah pecah.", "Beralih tugas terus-menerus menurunkan ketelitian dan memperpanjang waktu kerja.", "Tutup distraksi selama 25 menit lalu kerjakan satu tugas saja.", "flat", "split"),
    ("Komunikasi Jelas Tanpa Bertele-Tele", "Pesan yang jelas mengurangi salah paham sejak awal percakapan.", "Asumsi yang tidak diutarakan sering memicu ketegangan yang tak perlu.", "Nyatakan maksud dan batas waktu secara langsung namun tetap santun.", "happy", "solo"),
    ("Belajar Mengelola Ekspektasi Diri", "Target yang terlalu kaku mudah memicu kecewa saat realitas berubah.", "Menyesuaikan ekspektasi bukan menyerah, melainkan menjaga daya tahan.", "Evaluasi target mingguan dan sisakan ruang untuk hal tak terduga.", "think", "swirl"),
    ("Merapikan Ruang Kerja untuk Menenangkan Pikiran", "Meja atau layar yang penuh sering ikut membebani fokus visual.", "Lingkungan yang rapi membantu otak memproses informasi lebih tenang.", "Bersihkan satu area kecil di dekatmu selama lima menit hari ini.", "happy", "spot"),
    ("Menjaga Ritme Tidur di Tengah Jadwal Padat", "Tidur larut malam berulang membuat emosi lebih reaktif keesokan hari.", "Kualitas istirahat memengaruhi kesabaran serta kejernihan mengambil keputusan.", "Tetapkan jam berhenti menatap layar setidaknya 30 menit sebelum tidur.", "think", "split"),
    ("Mendengarkan Aktif Saat Orang Lain Berbicara", "Memotong pembicaraan sering membuat lawan bicara merasa tidak didengar.", "Perhatian penuh membangun kepercayaan tanpa perlu banyak nasihat.", "Ulangi inti kalimat lawan bicara sebelum memberi tanggapan.", "happy", "solo"),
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


FONT_CAP = load_font(42, bold=True)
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
    hist["used_fingerprints"] = hist.get("used_fingerprints", [])[-4000:]
    hist["used_base_titles"] = hist.get("used_base_titles", [])[-500:]
    HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


def save_daily_metadata(date_str: str, items: list[dict]):
    META_FILE.write_text(
        json.dumps({"date": date_str, "total_videos": len(items), "videos": items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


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
        ty = 115 + li * 60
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
    """
    Memilih topik psikologi utama terlebih dahulu; jika seluruh topik utama sudah dipakai
    di riwayat baru-baru ini (mentok), otomatis beralih ke riset topik berdekatan psikologi.
    """
    recent_set = set(used_base_titles[-len(PSYCH_BANK) * 2 :])
    day_shift = sum(int(ch) for ch in date_str if ch.isdigit())

    # Cari topik psikologi utama yang belum dipakai pada siklus berjalan
    unused_primary = [item for item in PSYCH_BANK if item[0] not in recent_set]
    if len(unused_primary) > slot_index:
        return unused_primary[slot_index], "psikologi_utama"

    # Jika bank psikologi utama mentok / penuh, otomatis ambil dari bank berdekatan psikologi
    near_pool = []
    for item in NEAR_PSYCH_BANK:
        near_pool.append(item)
    # Tambahkan variasi turunan otomatis dari NEAR_PSYCH_BANK agar stok berdekatan tetap luas
    for idx, item in enumerate(NEAR_PSYCH_BANK):
        base_t, hook, core, step, mood, vis = item
        near_pool.append((
            f"{base_t} (Sudut Pandang Praktis)",
            f"Dari sisi keseharian, {hook[0].lower() + hook[1:]}",
            core,
            step,
            mood,
            vis,
        ))

    chosen = near_pool[(slot_index + day_shift) % len(near_pool)]
    return chosen, "riset_berdekatan_psikologi"


def build_unique_video_spec(slot_index: int, date_str: str, used_fps: set[str], used_base_titles: list[str], request_prompt: str = ""):
    entry, topic_source = select_topic_entry(slot_index, date_str, used_base_titles)
    base_title, hook, core, step, mood, vis = entry
    req_tag = f" • Fokus: {request_prompt.strip()}" if request_prompt.strip() else ""
    hashtag_extra = " #kebiasaansehat #mindfulness #pengembangandiri" if topic_source != "psikologi_utama" else ""

    for attempt in range(60):
        edition = f" ({date_str} #{slot_index + 1})" if attempt == 0 else f" ({date_str} #{slot_index + 1}-{attempt + 1})"
        title = f"{base_title}{edition}"
        description = (
            f"Catatan psikologi harian #{slot_index + 1}{req_tag}. "
            f"{hook} {core} Langkah praktis: {step} #psikologi #kesehatanmental #edukasi{hashtag_extra}"
        )
        scenes = [
            (f"#{slot_index + 1:02d} • {base_title}", hook, "flat", vis),
            ("Mengapa Ini Terjadi?", core, mood, "swirl" if slot_index % 2 == 0 else vis),
            ("Langkah Kecil Hari Ini", step, "happy", "spot" if vis != "spot" else "solo"),
        ]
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

    out_mp4 = OUT_DIR / f"{date_str}_v{slot_index + 1:02d}_{fp}.mp4"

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
        "file": out_mp4.name,
        "title": title,
        "description": description,
        "topic_source": topic_source,
        "theme": theme["name"],
        "fingerprint": fp,
    }


async def generate_with_retry(slot_index: int, date_str: str, used_fps: set[str], used_base_titles: list[str], request_prompt: str = "", max_retries: int = 3) -> dict:
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            meta = await render_single_video(slot_index, date_str, used_fps, used_base_titles, request_prompt)
            out_path = OUT_DIR / meta["file"]
            if out_path.exists() and out_path.stat().st_size > 10_000:
                return meta
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(1.0)
    raise RuntimeError(f"Slot #{slot_index + 1} gagal setelah {max_retries} percobaan: {last_err}")


async def run_daily_batch(count: int = 12, request_prompt: str = ""):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    hist = load_history()
    used_fps = set(hist.get("used_fingerprints", []))
    used_base_titles = list(hist.get("used_base_titles", []))

    items = []
    for slot in range(count):
        meta = await generate_with_retry(
            slot_index=slot,
            date_str=date_str,
            used_fps=used_fps,
            used_base_titles=used_base_titles,
            request_prompt=request_prompt,
        )
        items.append(meta)
        print(f"[{slot + 1}/{count}] OK ({meta['topic_source']}) -> {meta['file']} | {meta['title']}")

    save_daily_metadata(date_str, items)
    hist["used_fingerprints"] = list(used_fps)
    hist["used_base_titles"] = used_base_titles
    hist.setdefault("runs", []).append({
        "date": date_str,
        "category": "psikologi",
        "count": len(items),
        "request_prompt": request_prompt,
        "videos": items,
    })
    save_history(hist)
    return items


def main():
    parser = argparse.ArgumentParser(description="Generator 12 video psikologi harian unik dengan ekspansi otomatis topik berdekatan.")
    parser.add_argument("--count", type=int, default=12, help="Target jumlah video per hari (default: 12)")
    parser.add_argument("--request-prompt", default="", help="Catatan request opsional bila diperlukan")
    args = parser.parse_args()
    asyncio.run(run_daily_batch(count=args.count, request_prompt=args.request_prompt))


if __name__ == "__main__":
    main()
